# ShardBrowser Vietnamese Auto Build

Bộ tự động build Launcher Windows x64 từ GitHub chính thức `ProxyShard/ShardBrowser`. Đây là bản build không chính thức, không có chữ ký Authenticode. Không chứa trình duyệt Chromium hoặc EXE.

## Thiết lập một lần

1. Giải nén ZIP. Tạo repository **Private** mới, trống trên https://github.com/new (không chọn README, .gitignore hay license tự động).
2. Mở Terminal/PowerShell trong thư mục chứa README.md, `.github`, `scripts` và `translations`. Cài Git for Windows nếu chưa có. Chạy từng lệnh dưới đây; thay `TEN-GITHUB` và `shardbrowser-vi` bằng tên của bạn. Git có thể hỏi đăng nhập trong trình duyệt.

```powershell
git init -b main
git add .
git commit -m "Initialize Vietnamese auto build"
git remote add origin https://github.com/TEN-GITHUB/shardbrowser-vi.git
git push -u origin main
```

Nếu Git yêu cầu danh tính, dùng `git config user.name "Your Name"` và `git config user.email "YOUR_EMAIL"` (có thể dùng email noreply GitHub), sau đó commit lại. Không đưa mật khẩu, cookie hay API key vào repo.

3. GitHub → Settings → Actions → General: cho phép Actions chạy (cần cho phép các action GitHub chính thức). Giữ quyền mặc định read-only nếu được; workflow chỉ xin `contents: write` riêng job publish. Nếu chính sách tổ chức cấm quyền này, cần chỉnh chính sách hoặc chỉ tải artifact.
4. Actions → **ShardBrowser Vietnamese Auto Build** → Run workflow → Run workflow. Để trống `tag` lấy bản stable mới nhất; nhập `v2.1.5` nếu muốn kiểm tra đúng bản nguồn dịch cũ. Không cần DeepSeek/GPT API.
5. Khi cả ba job discover, build, publish xanh: vào Releases của repo riêng, tải `ShardBrowser-Vietnamese-vX.Y.Z-x64-setup.exe` cùng `SHA256SUMS.txt`. Nếu publish lỗi nhưng build xanh, mở run → Artifacts → windows-vi để tải ZIP artifact. Lần đầu hãy thử trong máy ảo; sao lưu profile trước khi nâng cấp. Không bỏ qua cảnh báo bảo mật chỉ vì bản build tự tạo.

Sau lần thiết lập, GitHub kiểm tra stable mới theo lịch 6 giờ một lần (UTC, có thể trễ). Chỉ build nếu chưa có release tương ứng. Có thể chạy thủ công bất kỳ lúc nào. `rebuild` tạo release riêng khi muốn build lại cùng phiên bản. Repo private có hạn mức Actions và lưu trữ tùy gói; Windows runner thường tiêu tốn hạn mức nhanh hơn Linux. Xem Settings → Billing trước khi bật lịch. Có thể sửa cron hoặc tắt workflow để tiết kiệm.

## Bản dịch và cách cập nhật

- `translations/vi.json` là bản nguyên byte trích từ ZIP người dùng cung cấp, đủ 3.483 khóa; SHA-256 `b29dd8b6b1f5d5061ce1c81bd920fab2b427604b9047a10bafa3e9b51a999549`.
- `translations/en.json` là bản tiếng Anh đi kèm, dùng nhận biết câu gốc thay đổi. Không dùng mã thực thi của fork. Không ghi đè bản dịch gốc.
- Giữ câu dịch khi khóa **và nội dung tiếng Anh** vẫn khớp; bỏ khóa không còn dùng. Câu mới/thay đổi tạm dùng fallback tiếng Anh của upstream, không đoán nghĩa bằng AI. Kiểm tra biến nội suy, thẻ và URL. Nếu tỷ lệ khớp dưới 75% hoặc cấu trúc i18n thay đổi, build dừng.
- Mỗi release có `translations-pending.json` (câu gốc mới và câu cũ để tham khảo), `translation-overrides-template.json` và `build-info.json`. Điền tiếng Việt vào các mục trong template, **giữ nguyên trường en**, thêm các mục đã dịch vào `translations/overrides.json` (không xóa bản dịch bổ sung cũ). Bỏ mục chưa dịch; không để `vi` rỗng. Commit/push và chạy workflow thủ công với `rebuild` nếu cùng version.

Ví dụ `overrides.json`:

```json
{
  "example.title": {"en": "Example", "vi": "Ví dụ"}
}
```

Không có AI tự dịch trong bản này để tránh dịch sai và tránh đưa API secret vào quy trình build; bản dịch mới có thể được chuẩn bị thủ công rồi bổ sung.

## Kiểm soát nguồn và quyền

- Chỉ checkout stable release chính thức theo commit SHA đã phân giải từ GitHub. Không chạy workflow hoặc mã build từ fork Việt hóa. Không sử dụng cache build chéo phiên bản.
- `scripts/prepare.py` viết bản vá giới hạn đúng 5 đường dẫn: i18n/index.ts, vi.json, analytics.ts, tauri.conf.json và tauri.windows.conf.json. Backend Rust, runtime/CDN, dependencies, cửa sổ Windows gốc được giữ nguyên. Tắt Google Analytics trong module đã biết; không có đảm bảo mọi telemetry khác của upstream đều tắt. Team/Sync và local API vẫn theo upstream, hãy tắt trong Settings nếu không dùng. Chỉ giao diện Launcher tiếng Việt; bộ cài NSIS giữ cấu hình/ngôn ngữ mặc định của upstream.
- Tắt tạo updater artifacts và bỏ endpoint tự cập nhật Launcher chính chủ đã biết để không trực tiếp cài đè bản Việt hóa; có thể vẫn hiện thông báo/link release gốc. Hãy tải bản Việt từ repo riêng. Không can thiệp cập nhật engine Chromium. Không ký updater riêng.
- Các patch có kiểm tra điểm neo, phiên bản, commit, trạng thái git sạch, danh sách file được phép sửa. Nếu không khớp, dừng thay vì bỏ qua. `changes.diff` ghi diff file tracked; `build-info.json` chứa SHA-256 cả file dịch mới. Build chỉ nhận quyền đọc và không truyền secret dịch thuật/ký số. Job publish riêng không chạy EXE. Không phải sandbox tuyệt đối: mã upstream/dependency có thể thực thi trong runner và vẫn cần được tin cậy.
- Build chạy npm ci, upstream check:i18n, TypeScript/Vite và Tauri Windows. Không thay lockfile có chủ ý, không sửa backend để thay đổi chức năng trình duyệt.
- Không có khả năng chứng nhận sạch mã độc. Chromium tải từ CDN chính thức vẫn là binary đóng; không được xác minh bằng công cụ này. Kiểm tra bản build bằng Defender, kiểm thử mạng trong máy ảo không có tài khoản thật; hash chỉ xác nhận tính toàn vẹn file, không xác nhận an toàn.

## Kiểm thử cục bộ

`python -m unittest discover -s tests -v` (Python 3.10+). Có thể chạy script prepare trên checkout sạch của upstream để kiểm tra bản vá, trước khi cài dependency. `--out` phải là thư mục nằm ngoài checkout upstream.

Mã nguồn launcher: https://github.com/ProxyShard/ShardBrowser (MIT; LICENSE-ShardBrowser.txt). Tệp dịch lấy từ ZIP người dùng cung cấp; nguồn tác giả bản dịch chưa xác minh. Nên giữ repo private cho sử dụng cá nhân nếu chưa xác định quyền phân phối bản dịch.
