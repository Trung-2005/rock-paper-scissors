# Hướng dẫn CI/CD cho app Kéo–Búa–Bao (bản đã sửa)

Thư mục này là bản giải nén zip đã được chuẩn bị sẵn 2 workflow:
- `.github/workflows/ci.yml` — kiểm tra mỗi lần push / pull request.
- `.github/workflows/cd.yml` — khi push lên `main`: test → build Docker → smoke test → push image lên GHCR.

## Bước 1 — Copy ra thư mục làm việc cố định

Copy toàn bộ thư mục này (trừ `HUONG_DAN_CI_CD.md` nếu không muốn commit) ra chỗ cố định, ví dụ:

```powershell
mkdir D:\demo\keo-bua-bao
Copy-Item -Recurse "C:\Users\Admin\AppData\Local\Temp\opencode\rps-download\*" D:\demo\keo-bua-bao
cd D:\demo\keo-bua-bao
```

## Bước 2 — Tạo repo Git và đẩy lên GitHub

```powershell
git init -b main
git add .
git status                 # kiểm tra không có file rác (evidence, score.json)
git commit -m "feat: keo bua bao CLI + CI/CD"
gh repo create keo-bua-bao --private --source=. --push
```

Nếu không dùng `gh`: tạo repo rỗng trên github.com, rồi:

```powershell
git remote add origin https://github.com/<user>/keo-bua-bao.git
git push -u origin main
```

Lưu ý: tên repo/user có chữ hoa vẫn được — workflow tự hạ chữ thường khi đặt tag image.

## Bước 3 — Kiểm tra CI

Vào GitHub → tab **Actions** → workflow **CI** phải xanh. Nếu đỏ, bấm vào job `test` xem log.

## Bước 4 — Kiểm tra CD

Push lên `main` tự chạy **CD** (hoặc bấm *Run workflow* thủ công). Job `publish` tạo image:
- `ghcr.io/<user>/<repo>:latest`
- `ghcr.io/<user>/<repo>:<commit-sha>`

Xem ở GitHub → **Packages** (hoặc profile → Packages).

## Bước 5 — Kéo image về máy chạy thử

Package GHCR mặc định **private**. Cần Personal Access Token (classic) scope `read:packages`:

```powershell
$env:CR_PAT = "<token>"
$env:CR_PAT | docker login ghcr.io -u <github-username> --password-stdin
docker pull ghcr.io/<user>/<repo>:latest
docker run --rm ghcr.io/<user>/<repo>:latest python main.py play keo
```

Muốn tỉ số lưu lại giữa các lần chạy, mount volume cho `score.json`:

```powershell
mkdir D:\demo\data
docker run --rm -v D:\demo\data:/app ghcr.io/<user>/<repo>:latest python main.py play keo
```

## Những lỗi thường gặp

- **CD không chạy:** branch mặc định không phải `main` → sửa `branches: [main]` trong `cd.yml`, hoặc bấm *Run workflow*.
- **Push GHCR 403:** vào Settings → Actions → General → Workflow permissions → chọn *Read and write permissions*.
- **`docker pull` 401/denied:** chưa `docker login ghcr.io` hoặc token thiếu `read:packages`.
- **`docker run` in usage rồi thoát 1:** bình thường vì app CLI — phải truyền subcommand (`python main.py play keo`).
- **Không có cổng HTTP:** app CLI nên không dùng `-p`; “deploy” = chạy container với lệnh CLI.
- **CI đỏ ở bước pytest:** đảm bảo đã cài pytest trong workflow (đã có sẵn trong file).
