"""Helper được chép vào tests/ của project để QA tập trung vào assertion."""

from __future__ import annotations

import json as jsonlib
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from http.client import HTTPMessage
from html.parser import HTMLParser
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

PROJECT = Path(__file__).resolve().parents[1]


class HtmlNode(dict):
    """Node hỗ trợ cả dict và cú pháp thuộc tính thường gặp trong test HTML."""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def find(self, tag: str, **attrs: str | bool) -> HtmlNode | None:
        matches = html_elements(self, tag, **attrs)
        return matches[0] if matches else None


class HtmlResults(list[HtmlNode]):
    """Danh sách vẫn duyệt nhiều lần được, đồng thời hỗ trợ next(matches)."""

    def __next__(self) -> HtmlNode:
        cursor = getattr(self, "_next_cursor", 0)
        if cursor >= len(self):
            raise StopIteration
        self._next_cursor = cursor + 1
        return self[cursor]


def html_elements(source: str | dict | HtmlResults, tag: str | None = None,
                  *tags: str, **attrs: str | bool) -> HtmlResults:
    """Đọc node, fragment và text theo HTML thay vì phụ thuộc dấu nháy trong source."""
    parent = attrs.pop("parent", None)
    if isinstance(parent, dict):
        source = parent
    if isinstance(source, HtmlResults):
        root = next((node for node in source if node.get("tag_name") == "html"), None)
        if root is not None:
            source = root["html"]
        elif len(source) == 1:
            source = source[0]["html"]
        else:
            source = "".join(node.get("html", "") for node in source)
    if isinstance(source, dict):
        source = source['html']
    offsets = [0]
    for line in source.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line))
    class Parser(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.elements = []
            self.stack = []

        def position(self):
            line, column = self.getpos()
            return offsets[line - 1] + column

        def handle_starttag(self, name, attributes):
            values = dict(attributes)
            if 'method' in values and values['method'] is not None:
                values['method'] = values['method'].upper()
            start = self.position()
            node = {'name': name, 'attrs': values, 'start': start,
                    'end': start + len(self.get_starttag_text()), 'text': []}
            self.elements.append(node)
            if name not in {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
                            'link', 'meta', 'param', 'source', 'track', 'wbr'}:
                self.stack.append(node)

        def handle_endtag(self, name):
            for index in range(len(self.stack) - 1, -1, -1):
                if self.stack[index]['name'] == name:
                    end = source.find('>', self.position()) + 1
                    for node in self.stack[index:]:
                        node['end'] = end
                    del self.stack[index:]
                    break

        def handle_data(self, data):
            for node in self.stack:
                node['text'].append(data)
    parser = Parser()
    parser.feed(source)
    parser.close()
    for node in parser.stack:
        node['end'] = len(source)
    expected = {(key.replace('_', '-') if key.startswith(('data_', 'aria_'))
                 else 'class' if key == 'class_' else key): value for key, value in attrs.items()}
    accepted_tags = {value.lower() for value in (tag, *tags) if value is not None}
    result = HtmlResults()
    for node in parser.elements:
        values = node['attrs']
        if accepted_tags and node['name'] not in accepted_tags:
            continue
        if not all((key in values if value is True else key not in values if value is False
                    else value(values.get(key)) if callable(value)
                    else values.get(key) == (value.upper() if key == 'method' and isinstance(value, str) else value))
                   for key, value in expected.items()):
            continue
        fragment = source[node['start']:node['end']]
        result.append(HtmlNode({**values, 'attrs': values, 'tag_name': node['name'], 'tag': fragment,
                                'html': fragment, 'text': ''.join(node['text']).strip()}))
    return result


def run_cli(cwd: Path, *args: str, input: str | None = None) -> subprocess.CompletedProcess[str]:
    """Mỗi subprocess dùng cwd riêng và đóng stdin để test không treo."""
    Path(cwd).mkdir(parents=True, exist_ok=True)
    # Bảng acceptance có thể chứa cả lệnh `main.py ...`, trong khi helper
    # đã thêm đường dẫn entrypoint vào argv.
    if args and str(args[0]) in {"main.py", "python"}:
        args = args[1:]
        if args and str(args[0]) == "main.py":
            args = args[1:]
    return subprocess.run(
        [sys.executable, str(PROJECT / "main.py"), *map(str, args)],
        cwd=cwd, input=input or "", capture_output=True, text=True,
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
        encoding="utf-8", errors="replace", timeout=20, check=False,
    )


@dataclass(frozen=True)
class Response:
    """Cùng một dạng kết quả cho status thành công, lỗi và redirect."""

    status: int
    body: bytes
    headers: HTTPMessage

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return jsonlib.loads(self.body)

    @property
    def status_code(self) -> int:
        """Alias quen thuộc nhưng vẫn là status thật của cùng HTTP response."""
        return self.status


class _KeepRedirect(HTTPRedirectHandler):
    def redirect_request(
        self, req: Request, fp: Any, code: int, msg: str, headers: HTTPMessage, newurl: str,
    ) -> None:
        return None


def request(
    method: str, path: str, *, json: object = None, form: dict | None = None,
    data: bytes | None = None, headers: dict[str, str] | None = None,
    params: dict | None = None,
    files: dict[str, tuple[str, bytes] | tuple[str, bytes, str]] | None = None,
) -> Response:
    """Giữ status và Location để assertion redirect phản ánh response đầu tiên."""
    if not path.startswith("/"):
        raise ValueError("path phải bắt đầu bằng /")
    if params:
        path += ("&" if "?" in path else "?") + urlencode(params, doseq=True)
    fields = dict(headers or {})
    if json is not None:
        data = jsonlib.dumps(json, ensure_ascii=False).encode("utf-8")
        fields.setdefault("Content-Type", "application/json")
    elif form is not None:
        data = urlencode(form, doseq=True).encode("utf-8")
        fields.setdefault("Content-Type", "application/x-www-form-urlencoded")
    elif files:
        from uuid import uuid4

        boundary = uuid4().hex
        parts = []
        for field, (filename, content, *media_type) in files.items():
            if any(char in field + filename for char in '\r\n"'):
                raise ValueError("Tên multipart không hợp lệ")
            content_type = media_type[0] if media_type else "application/octet-stream"
            if "\r" in content_type or "\n" in content_type:
                raise ValueError("Content-Type multipart không hợp lệ")
            if not isinstance(content, (bytes, bytearray)):
                if hasattr(content, "getvalue"):
                    content = content.getvalue()
                elif hasattr(content, "read"):
                    stream = content
                    position = stream.tell() if hasattr(stream, "tell") else None
                    stream.seek(0) if hasattr(stream, "seek") else None
                    content = stream.read()
                    if position is not None and hasattr(stream, "seek"):
                        stream.seek(position)
                elif isinstance(content, str):
                    content = content.encode("utf-8")
                else:
                    raise TypeError("multipart content must be bytes or a binary file")
            if isinstance(content, bytearray):
                content = bytes(content)
            parts.extend([
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
                f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"),
                content, b"\r\n",
            ])
        parts.append(f"--{boundary}--\r\n".encode("ascii"))
        data = b"".join(parts)
        fields.setdefault("Content-Type", f"multipart/form-data; boundary={boundary}")
    base = os.environ["BASE_URL"].rstrip("/")
    req = Request(base + path, data=data, headers=fields, method=method.upper())
    opener = build_opener(_KeepRedirect)
    try:
        response = opener.open(req, timeout=10)
    except HTTPError as exc:
        response = exc
    with response:
        return Response(response.code, response.read(), response.headers)


def ws_connect(path: str) -> Any:
    """Đổi scheme từ BASE_URL và dùng client đã cài trong image HTTP."""
    from websockets.sync.client import connect

    if not path.startswith("/"):
        raise ValueError("path phải bắt đầu bằng /")
    base = urlsplit(os.environ["BASE_URL"])
    scheme = "wss" if base.scheme == "https" else "ws"
    url = urlunsplit((scheme, base.netloc, base.path.rstrip("/") + path, "", ""))
    return connect(url, open_timeout=5, close_timeout=5)
