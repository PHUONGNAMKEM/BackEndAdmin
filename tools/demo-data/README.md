# Bộ sinh dữ liệu demo

`data.py` chứa dữ liệu gốc viết tay: phòng ban, chức vụ, 53 nhân sự, khóa đào tạo, loại thưởng/phạt.
`gen_seed.py` sinh ra `04_seed_demo_company.sql` và `05_remove_demo_company.sql` ở thư mục gốc repo.

Chạy lại ra cùng một kết quả: id là uuid5, số ngẫu nhiên có seed cố định.

```bash
python tools/demo-data/gen_seed.py .
```

## Mật khẩu demo

Mật khẩu chung của các tài khoản demo nằm trong `tools/demo-data/demo_password.txt`.

- File này đã được ignore, không commit.
- Nếu chưa có file, script sẽ tự sinh một mật khẩu ngẫu nhiên mạnh.
- Repo chỉ chứa hash PBKDF2-SHA512 (ASP.NET Identity v3) của mật khẩu này.

## Logic lương

Lương các tháng 06–11/2026 được tính đúng theo `PayrollController.CalculateEmployeePayroll`. Vì vậy, khi chốt lại một kỳ, app sẽ ra cùng con số.
