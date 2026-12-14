# Triển khai HRM lên 1 VPS Ubuntu (FastPanel + Cloudflare)

Frontend (React) và backend (.NET 9 + SQL Server) cùng chạy trên **một** VPS Ubuntu đã cài FastPanel:

```
Trình duyệt
  │  https://hrm.frontend.ifanit.io.vn  ──► FastPanel (nginx) ──► file tĩnh dist/ của frontend
  │  https://hrm-api.ifanit.io.vn       ──► FastPanel (nginx, Reverse proxy)
  │                                            └─► http://127.0.0.1:5246  backend .NET (systemd: hrm-api)
  │                                                   └─► 127.0.0.1:1433  SQL Server 2022 Express (Docker)
DNS: Cloudflare
```

Chỉ cổng 80/443 (nginx của FastPanel) mở ra internet. Backend và SQL Server chỉ nghe ở `127.0.0.1`.

> `hrm-api.ifanit.io.vn` là tên gợi ý, có thể đổi (vd `hrm.backend.ifanit.io.vn`).
> Tên **một cấp** như `hrm-api.ifanit.io.vn` có lợi: sau này bật được proxy cam của Cloudflare
> (chứng chỉ miễn phí của Cloudflare chỉ phủ `*.ifanit.io.vn`, không phủ `a.b.ifanit.io.vn`).

---

## 0. Yêu cầu VPS

| | |
|---|---|
| CPU | **x86_64** (Hetzner CX / CPX). **Không** dùng ARM (Hetzner CAX): SQL Server không chạy trên ARM |
| RAM | **≥ 4GB** (SQL Server cần tối thiểu 2GB; script tự tạo thêm swap 2GB nếu chưa có) |
| Ổ đĩa | ≥ 20GB trống (SQL Server image ~1.6GB, .NET SDK ~0.8GB) |
| OS | Ubuntu 20.04 / 22.04 / 24.04 |

Khôi phục từ snapshot cũ: Hetzner Console → **Add Server** → mục *Image* chọn tab **Snapshots** → chọn snapshot.
Gói chọn phải cùng kiến trúc x86 và ổ đĩa ≥ ổ của máy cũ.
Máy mới thường nhận **IP mới**: nhớ sửa bản ghi DNS ở bước 2.

**Firewall** (Hetzner Firewall hoặc firewall của FastPanel): chỉ mở 22 (SSH), 80, 443 và cổng đăng nhập
FastPanel (mặc định 8888). **Không** mở 1433 và 5246.

---

## 1. Đưa code backend lên VPS

Code đã sửa để chạy được trên Linux (thư mục `redeploy/DeTaiQuanLyNhanSu` trên máy Windows).

**Cách A — qua GitHub (khuyên dùng, sau này cập nhật chỉ cần `git pull`):**
push các thay đổi lên repo, rồi trên VPS:

```bash
ssh root@<IP_VPS>
cd /root
git clone https://github.com/Hoctapjs/DeTaiQuanLyNhanSu.git
cd DeTaiQuanLyNhanSu
```

**Cách B — không push, copy thẳng từ máy Windows** (PowerShell trên máy bạn):

```powershell
scp -r "C:\Users\Lenovo\Downloads\ThucTap\UI_Admin_Nam\redeploy\DeTaiQuanLyNhanSu" root@<IP_VPS>:/root/
```

---

## 2. DNS trên Cloudflare

Cloudflare → domain `ifanit.io.vn` → **DNS → Records**:

| Type | Name | Content | Proxy |
|---|---|---|---|
| A | `hrm.frontend` | `<IP_VPS>` | **DNS only** (mây xám), giống như trước |
| A | `hrm-api` | `<IP_VPS>` | **DNS only** (mây xám) khi cấp chứng chỉ |

Muốn bật mây cam cho `hrm-api` (ẩn IP thật, chống DDoS): làm *sau* khi đã có chứng chỉ Let's Encrypt,
và đặt **SSL/TLS → Overview → Full (strict)**. SignalR (WebSocket) vẫn chạy qua Cloudflare.

---

## 3. Cài backend + database (1 lệnh)

```bash
cd /root/DeTaiQuanLyNhanSu
sudo bash deploy/vps-ubuntu/setup-vps.sh
```

Lần đầu mất khoảng 5–10 phút. Script tự làm hết:

1. Cài gói hệ thống: font cho PDF tiếng Việt, ICU cho múi giờ, swap 2GB nếu chưa có.
2. Cài Docker và chạy **SQL Server 2022 Express** (miễn phí, giới hạn 10GB/DB), chỉ nghe ở `127.0.0.1:1433`, mật khẩu `sa` ngẫu nhiên lưu ở `/opt/hrm-sql/.env`.
3. Cài **.NET 9 SDK** vào `/usr/share/dotnet`.
4. **Tạo DB `HRM` từ đầu** (chỉ khi chưa có): `00_create_schema.sql` → `02_seed_roles_permissions.sql`, và tạo login riêng `hrm_app` cho app.
5. Build backend (`dotnet publish`) và chép vào `/opt/hrm-api`.
6. Tạo file cấu hình `/etc/hrm-api/hrm-api.env` (JWT key ngẫu nhiên, chuỗi kết nối, SMTP, CORS…), thay cho `appsettings.json`.
7. Cài service **systemd `hrm-api`**: tự chạy khi khởi động máy, tự chạy lại khi lỗi.

Kết thúc thấy dòng `Backend đã chạy ở http://127.0.0.1:5246` là được.

> Nếu frontend không ở `https://hrm.frontend.ifanit.io.vn`, chạy lần đầu với:
> `sudo FRONTEND_URL=https://ten-mien-frontend bash deploy/vps-ubuntu/setup-vps.sh`
> (hoặc sửa `App__FrontendUrl`, `Cors__AllowedOrigins__0` trong `/etc/hrm-api/hrm-api.env` rồi `sudo systemctl restart hrm-api`).

---

## 4. FastPanel: site cho API (reverse proxy)

1. FastPanel → **Sites → Create site** → domain `hrm-api.ifanit.io.vn`.
2. Mở site → **Settings → Backend (PHP, Reverse proxy, etc.)** → chọn **Reverse proxy** → địa chỉ: `http://127.0.0.1:5246` → Save.
3. **Settings → HTTPS (SSL)** → cấp chứng chỉ **Let's Encrypt** → bật *HTTPS redirect*.
4. Kiểm tra: mở `https://hrm-api.ifanit.io.vn/swagger` → thấy trang Swagger là xong.

### 4b. VPS không có FastPanel: nginx + Let's Encrypt

Dùng file [nginx-hrm-api.conf](nginx-hrm-api.conf). Các lệnh cài đặt nằm ở đầu file; `certbot` tự cấp và tự gia hạn HTTPS.
DNS của domain API phải trỏ về IP VPS (mây xám) **trước** khi chạy `certbot`.

### Frontend trên Vercel thay vì VPS

1. Vercel → **Add New → Project** → import repo `FrontEndAdmin` (repo đã có `vercel.json`).
2. **Environment Variables:** `VITE_BACKEND_URL=https://hrm-api.ifanit.io.vn` → Deploy.
3. (Tuỳ chọn) **Settings → Domains** → thêm `hrm.frontend.ifanit.io.vn`. Trên Cloudflare tạo CNAME `hrm.frontend` → giá trị Vercel đưa ra, để **DNS only**.
4. Trên VPS, cho phép domain Vercel gọi API: thêm vào `/etc/hrm-api/hrm-api.env`
   ```
   Cors__AllowedOrigins__1=https://<tên-project>.vercel.app
   ```
   rồi `sudo systemctl restart hrm-api`. `https://hrm.frontend.ifanit.io.vn` đã được cho phép sẵn trong code.
   Nếu frontend chính là domain Vercel, sửa luôn `App__FrontendUrl` và `ContractMaintenance__HrmUrl` (link trong email).

---

## 5. Tạo tài khoản đăng nhập

Phân quyền trong code:
- **Admin** quản lý tài khoản.
- **Phòng ban / Chức vụ / Hợp đồng** chỉ role **HR / Manager** vào được.

Vì vậy nên tạo cả hai tài khoản:

```bash
cd /root/DeTaiQuanLyNhanSu
sudo bash deploy/vps-ubuntu/create-account.sh admin 'MatKhauManh@123' Admin admin@ifanit.io.vn "Quản trị viên"
sudo bash deploy/vps-ubuntu/create-account.sh hr    'MatKhauManh@123' HR    hr@ifanit.io.vn    "Phòng nhân sự"
```

---

## 6. Frontend: build lại với địa chỉ backend mới

Bản frontend nằm sẵn trên snapshot được build với backend cũ `https://hrmadmin.huynhthanhson.io.vn`
(địa chỉ này bị "đóng cứng" vào file JS lúc build), nên **phải build lại**:

1. Máy Windows, thư mục `redeploy/FrontEndAdmin`, sửa file `.env.production`:
   ```
   VITE_BACKEND_URL=https://hrm-api.ifanit.io.vn
   ```
2. Build:
   ```powershell
   npm ci
   npm run build
   ```
3. Đưa thư mục `dist/` lên VPS, chọn một trong hai:
   - **Script deploy cũ**: trong `package.json`, script `deploy` rsync `dist/` lên
     `/home/deploy/adminHRM/FrontEnd/dist` rồi chạy `/home/deploy/deploy_frontend.sh` trên VPS.
     Script này nằm sẵn trong snapshot. Sửa IP `157.180.72.135` thành IP mới rồi chạy
     `npm run deploy` trong WSL/Ubuntu (Windows không có sẵn `rsync`).
   - **Thủ công**: FastPanel → site `hrm.frontend.ifanit.io.vn` → **File manager** → xoá file cũ trong thư mục gốc
     của site → upload nội dung bên trong `dist/` (zip lên rồi giải nén cũng được).
4. Mở `https://hrm.frontend.ifanit.io.vn`, đăng nhập bằng tài khoản ở bước 5.

> Mẹo: nếu bạn/nhóm còn quản lý domain `huynhthanhson.io.vn`, có thể trỏ `hrmadmin.huynhthanhson.io.vn` về VPS
> (tạo site reverse proxy như bước 4 với domain đó). Khi đó bản frontend cũ trên snapshot chạy được luôn, không cần build lại.

---

## 7. Email (SMTP) và push notification

Sửa `/etc/hrm-api/hrm-api.env` rồi chạy `sudo systemctl restart hrm-api`.

**Email:**
```
Smtp__Host=smtp.gmail.com
Smtp__Port=587
Smtp__User=email-cua-ban@gmail.com
Smtp__Pass=<App password 16 ký tự, viết liền>
Smtp__FromEmail=email-cua-ban@gmail.com
```
**Hetzner chặn cổng gửi mail 25 và 465**, nên phải dùng cổng **587** (code đã hỗ trợ STARTTLS).

**Push notification cho app mobile (tuỳ chọn):**
1. Lấy file service account JSON của Firebase (file cũ `plexiform-muse-…-firebase-adminsdk-….json`, hoặc tạo key mới trong Firebase Console → Project settings → Service accounts).
2. Chép vào `/etc/hrm-api/firebase-adminsdk.json`.
3. Chạy lại `setup-vps.sh`, hoặc chạy `chown root:hrm` + `chmod 640` cho file rồi restart.

Không có file này thì backend vẫn chạy, chỉ bỏ qua push notification.

---

## 8. Cập nhật code về sau

```bash
cd /root/hrm-src && git pull
sudo FRONTEND_URL=https://hrm.frontend.ifanit.io.vn bash deploy/vps-ubuntu/setup-vps.sh
```

Database, file cấu hình và avatar/PDF đã upload được giữ nguyên.

### 8b. Tự động deploy khi push lên GitHub (GitHub Actions)

Sau khi cài, mỗi lần push lên nhánh `master` của BackEndAdmin:
1. GitHub build thử. Code lỗi build thì dừng ở đây, VPS không bị đụng tới.
2. GitHub SSH vào VPS chạy [auto-deploy.sh](auto-deploy.sh): `git pull`, build, thay app, restart, kiểm tra API.
3. Bản mới không chạy thì script tự trả lại bản cũ. Tab **Actions** trên GitHub báo đỏ.

`auto-deploy.sh` **không** áp dụng thay đổi về database (file `.sql`), file env, nginx hay `hrm-api.service`. Khi commit có các thay đổi đó, log sẽ nhắc bạn chạy tay `setup-vps.sh` như trên.

**Cài 1 lần, trên VPS:**
```bash
# 1. Tạo khoá riêng cho GitHub (không đặt mật khẩu cho khoá)
ssh-keygen -t ed25519 -N '' -C github-actions-hrm -f /root/.ssh/hrm_deploy

# 2. Cho phép khoá này đăng nhập, nhưng CHỈ chạy được auto-deploy.sh (không mở được shell)
echo "restrict,command=\"/bin/bash /root/hrm-src/deploy/vps-ubuntu/auto-deploy.sh\" $(cat /root/.ssh/hrm_deploy.pub)" >> /root/.ssh/authorized_keys

# 3. Thử chạy tay 1 lần (lần đầu sẽ build lại bản hiện tại)
bash /root/hrm-src/deploy/vps-ubuntu/auto-deploy.sh

# 4. In ra 2 giá trị để dán vào GitHub
echo "===== VPS_KNOWN_HOSTS ====="; echo "103.72.56.46 $(cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub)"
echo "===== VPS_SSH_KEY (copy cả dòng BEGIN và END) ====="; cat /root/.ssh/hrm_deploy
```

**Trên GitHub:** repo BackEndAdmin → **Settings → Secrets and variables → Actions → New repository secret**, tạo 3 secret:

| Name | Value |
|---|---|
| `VPS_HOST` | `103.72.56.46` |
| `VPS_KNOWN_HOSTS` | dòng in ra ở mục `VPS_KNOWN_HOSTS` |
| `VPS_SSH_KEY` | toàn bộ khoá in ra, gồm cả dòng `-----BEGIN…` và `-----END…` |

Xong vào tab **Actions → Deploy backend lên VPS → Run workflow** để thử.

- Xem log deploy trên VPS: `tail -n 50 /var/log/hrm-deploy.log`.
- Ép build lại dù không có commit mới: `FORCE=1 bash /root/hrm-src/deploy/vps-ubuntu/auto-deploy.sh`.
- Thu hồi quyền deploy: xoá dòng `github-actions-hrm` trong `/root/.ssh/authorized_keys`.
- **Không sửa code trực tiếp trong `/root/hrm-src`** trên VPS, vì `git pull` sẽ không chạy được. Sửa trên máy rồi push.

## 9. Sao lưu database

```bash
sudo /opt/hrm-sql/backup-db.sh                                                   # sao lưu ngay
echo '0 2 * * * root /opt/hrm-sql/backup-db.sh' | sudo tee /etc/cron.d/hrm-backup  # tự động 2h sáng mỗi ngày
```

- File `.bak` nằm ở `/opt/hrm-sql/backups`, giữ 14 bản gần nhất.
- Nên định kỳ tải về máy khác: VPS hỏng là mất cả backup.

**Khôi phục:**
```bash
set -a; . /opt/hrm-sql/.env; set +a
sudo systemctl stop hrm-api
docker exec -e SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" hrm-sqlserver /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C \
  -Q "RESTORE DATABASE [HRM] FROM DISK = N'/var/opt/mssql/backups/<file>.bak' WITH REPLACE"
sudo bash deploy/vps-ubuntu/setup-vps.sh   # gắn lại login hrm_app cho DB vừa khôi phục
```

---

## 10. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| `$'\r': command not found` khi chạy script | File bị đổi sang xuống dòng Windows: `sed -i 's/\r$//' deploy/vps-ubuntu/*.sh` |
| `port is already allocated` (cổng 1433 đã bị dùng) | Lần cài đầu chạy với cổng khác: `sudo SQL_PORT=14330 bash deploy/vps-ubuntu/setup-vps.sh` |
| Vừa reboot VPS, đăng nhập lỗi 500 trong ~30 giây đầu | Bình thường: SQL Server đang khởi động, backend tự kết nối lại sau vài giây |
| `https://hrm-api…` báo **502 Bad Gateway** | Backend chưa chạy: `systemctl status hrm-api`, `journalctl -u hrm-api -n 100` |
| Đăng nhập báo lỗi **CORS** (F12 → Console) | Domain frontend phải khớp `Cors__AllowedOrigins__0` trong `/etc/hrm-api/hrm-api.env` (không có `/` ở cuối) |
| F5 ở trang con (vd `/employee`) ra **404** | Site frontend thiếu cấu hình SPA: nginx cần `try_files $uri $uri/ /index.html;` |
| Lỗi đăng nhập SQL / backend không kết nối DB | `docker ps` (container `hrm-sqlserver` phải `Up`), `docker logs hrm-sqlserver --tail 50` |
| Thông báo realtime chậm | SignalR tự chuyển sang long-polling nếu proxy không hỗ trợ WebSocket: vẫn chạy được |
| Không gửi được email | Hetzner chặn 25/465: dùng `Smtp__Port=587` |
| Xem trang Hangfire (job nền) | Chỉ mở từ chính VPS: `ssh -L 5246:127.0.0.1:5246 root@<IP_VPS>` rồi mở `http://localhost:5246/hangfire` |

## Đã kiểm thử

Kiểm thử trên một Ubuntu 24.04 mới tinh (có systemd), chạy đúng các lệnh ở trên. Mọi mục đều đạt:

| Hạng mục | Kết quả |
|---|---|
| Cài lần đầu (`setup-vps.sh`) | Thành công |
| Tạo tài khoản Admin + HR, đăng nhập, phân quyền HR/Admin | Đạt |
| Múi giờ `SE Asia Standard Time` trên Linux (chấm công, Hangfire, thông báo); giờ SQL Server | Đạt, +07:00 |
| PDF hồ sơ + báo cáo tổng hợp | Đạt, tiếng Việt đủ dấu (font Lato có sẵn trong QuestPDF) |
| Xuất Excel | Đạt |
| Upload avatar | Đạt, link trả về `https://<domain API>` |
| Qua nginx: Swagger, login, WebSocket của cả 3 hub SignalR | Đạt (WebSocket 101) |
| Trang Hangfire khi truy cập từ ngoài | Bị chặn (401) |
| Chạy lại `setup-vps.sh` (cập nhật code) | Giữ nguyên DB, avatar, JWT key; token cũ vẫn dùng được |
| Sao lưu DB | Đạt |
| Tự chạy lại sau khi khởi động máy | Đạt |

Phần chưa kiểm thử được: giao diện FastPanel, Let's Encrypt và Cloudflare (chỉ làm được trên VPS thật), gửi email, Firebase.

**Lưu ý bảo mật có sẵn trong code:** `PayrollController`, `AttendanceController`, `SalaryController`
không có `[Authorize]`, nên ai biết địa chỉ API cũng gọi được mà không cần đăng nhập.
Nên bổ sung `[Authorize]` (kiểm tra cả app mobile) trước khi dùng dữ liệu thật.
