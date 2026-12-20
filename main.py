"""Entrypoint do orchestrator sinh — không phải code agent."""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "src/cli_handler.py"
# Root đứng trước để import src.*; src/ đứng trước các thư mục module
# nhưng sau stdlib để package sinh như http/ không che http.client.
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / 'src'))

for _extra in (
    ROOT / "src",
):
    sys.path.append(str(_extra))

_namespace = runpy.run_module("src.cli_handler", alter_sys=True)
raise SystemExit(_namespace["main"]())
