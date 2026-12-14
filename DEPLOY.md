# Triển khai lại HRM

- Backend: thư mục `DeTaiNhanSu/` (.NET 9, SQL Server, Hangfire, SignalR, QuestPDF, Firebase tuỳ chọn)
- Frontend: repo `FrontEndAdmin` (Vite + React), đọc URL backend từ `VITE_BACKEND_URL`

> **Chạy trên VPS Ubuntu (FastPanel + Cloudflare):** xem [deploy/vps-ubuntu/HUONG_DAN.md](deploy/vps-ubuntu/HUONG_DAN.md).
> Chỉ một lệnh `sudo bash deploy/vps-ubuntu/setup-vps.sh` là cài xong SQL Server (Docker), tạo DB và chạy backend bằng systemd.

## 1. Cấu hình backend

`appsettings.json` không có trong git. Dùng `DeTaiNhanSu/appsettings.Template.json` làm mẫu, hoặc đặt biến môi trường (dấu `__` thay cho `:`).

| Biến | Bắt buộc | Ghi chú |
|---|---|---|
| `ConnectionStrings__Default` | có | Chuỗi kết nối SQL Server |
| `Jwt__Key` | có | Chuỗi ngẫu nhiên, ít nhất 32 ký tự. Đổi key thì mọi token cũ hết hiệu lực |
| `Jwt__Issuer`, `Jwt__Audience` | có | `hrm-api`, `hrm-clients` |
| `Jwt__AccessTokenMinutes` | không | Mặc định 60. Bản cũ dùng 10080 |
| `Cors__AllowedOrigins__0` | có | Domain frontend, vd `https://hrm-admin.vercel.app` (không có `/` ở cuối) |
| `App__FrontendUrl` | nên có | Link đăng nhập trong email gửi nhân viên |
| `Smtp__Host`, `Smtp__Port`, `Smtp__User`, `Smtp__Pass`, `Smtp__FromEmail`, `Smtp__DisplayName` | nên có | Gửi mail tài khoản mới / quên mật khẩu. Port 465 = SSL, 587/2525 = STARTTLS |
| `Firebase__CredentialsJson` hoặc `Firebase__CredentialsPath` | không | Chỉ để push notification cho app mobile. Không có thì backend vẫn chạy |

## 2. Database

**Có backup DB cũ (.bak / .bacpac):** restore vào SQL Server mới là xong, KHÔNG chạy các script bên dưới.

**DB mới, trống:**

1. Chạy `00_create_schema.sql`. Lưu ý: `dotnet ef database update` KHÔNG chạy được trên DB trống vì một số migration tạo trùng cột/bảng.
2. Chạy `02_seed_roles_permissions.sql`: tạo roles, permissions, "system user" (bắt buộc cho audit log), phòng ban và chức vụ mặc định.
3. Mở `/swagger` và gọi `POST /api/Auth/register` để tạo tài khoản.
4. Chạy `03_assign_role.sql` để gán role. Nên tạo ít nhất 1 tài khoản **Admin** (quản lý tài khoản/role) và 1 tài khoản **HR** (phòng ban, chức vụ, hợp đồng, lương... chỉ HR/Manager mới dùng được).

Đã thử trên SQL Server Express: schema → seed → register → login → các API HR → SignalR đều chạy.

## 3. Chạy backend

### Cách A: máy Windows + Cloudflare Tunnel (miễn phí, đủ chức năng, máy phải bật)

```powershell
dotnet publish DeTaiNhanSu -c Release -o C:\hrm-api
# đặt appsettings.json (+ file Firebase nếu có) vào C:\hrm-api
cd C:\hrm-api
dotnet DeTaiNhanSu.dll --urls http://localhost:5246
```

Trong Cloudflare Zero Trust → Networks → Tunnels → Create tunnel, chọn Windows và chạy lệnh `cloudflared service install <token>` mà dashboard đưa ra. Sau đó thêm Public hostname `hrm-api.<domain>` trỏ về `http://localhost:5246`.

### Cách B: Render (Docker, free) + Azure SQL Database free offer

- Render → New Web Service → chọn repo này, runtime Docker (dùng `Dockerfile` ở thư mục gốc), rồi khai báo các biến ở mục 1.
- Giới hạn của gói free:
  - Ngủ sau 15 phút không có request, lần mở đầu mất khoảng 1 phút. Job Hangfire (đánh vắng, auto checkout) chỉ chạy khi backend đang thức.
  - Ổ đĩa không lưu lại: avatar và PDF trong `wwwroot` mất sau mỗi lần restart hoặc deploy.
  - Chặn SMTP cổng 25/465/587: phải dùng relay hỗ trợ cổng 2525 (Brevo, SMTP2GO...).
- Azure SQL free: khoảng 100.000 vCore-giây/tháng. Đừng dùng dịch vụ ping giữ backend luôn thức: Hangfire sẽ giữ DB chạy liên tục và hết quota sau vài ngày.
- Connection string Azure nên có `Connection Timeout=60` vì DB đang tạm dừng cần thời gian khởi động lại.

## 4. Frontend (Vercel)

Import repo `FrontEndAdmin` → Framework: Vite → Environment Variable `VITE_BACKEND_URL=https://<url backend>` (không có `/` ở cuối) → Deploy. File `vercel.json` đã cấu hình để reload các trang con không bị 404.

Sau khi có domain Vercel, thêm domain đó vào `Cors__AllowedOrigins__0` của backend.

## Lưu ý bảo mật có từ trước

`PayrollController`, `AttendanceController`, `SalaryController` không có `[Authorize]` ở cấp class: một số endpoint lương / chấm công trả dữ liệu mà không cần đăng nhập. Cần xem lại trước khi public backend.
