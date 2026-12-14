#!/usr/bin/env bash
# Tạo tài khoản đăng nhập HRM (qua API /api/Auth/register) rồi gán role + phòng ban/chức vụ mặc định.
#   sudo bash deploy/vps-ubuntu/create-account.sh <username> <mật khẩu> <role> [email] [họ tên]
#   role: Admin | HR | Manager | Employee
# Ví dụ (nên tạo 1 Admin + 1 HR: Admin quản lý tài khoản, HR mới vào được Phòng ban/Chức vụ/Hợp đồng):
#   sudo bash deploy/vps-ubuntu/create-account.sh admin 'MatKhauManh@123' Admin admin@ifanit.io.vn "Quản trị viên"
#   sudo bash deploy/vps-ubuntu/create-account.sh hr    'MatKhauManh@123' HR    hr@ifanit.io.vn    "Phòng nhân sự"
# Nếu username đã tồn tại thì chỉ gán lại role.
set -euo pipefail

if [ $# -lt 3 ]; then sed -n '2,8p' "$0"; exit 1; fi
USERNAME=$1; PASSWORD=$2; ROLE=$3
EMAIL=${4:-$USERNAME@example.com}; FULLNAME=${5:-$USERNAME}

ENV_FILE=/etc/hrm-api/hrm-api.env
SQL_DIR=/opt/hrm-sql
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSIGN_SQL="$SCRIPT_DIR/../../03_assign_role.sql"

die() { printf '\033[1;31m[x] %s\033[0m\n' "$*" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || die "Hãy chạy bằng sudo"
[[ "$USERNAME" =~ ^[A-Za-z0-9._@-]+$ ]] || die "Username chỉ gồm chữ, số và . _ @ -"
case "$ROLE" in Admin|HR|Manager|Employee) ;; *) die "Role phải là Admin | HR | Manager | Employee";; esac
[ -f "$ENV_FILE" ] || die "Chưa có $ENV_FILE. Chạy setup-vps.sh trước."
[ -f "$ASSIGN_SQL" ] || die "Không thấy $ASSIGN_SQL"

port=$(sed -nE 's#^ASPNETCORE_URLS=.*:([0-9]+).*#\1#p' "$ENV_FILE" | head -n1)
db=$(sed -nE 's#^ConnectionStrings__Default=.*Database=([^;]+);.*#\1#p' "$ENV_FILE" | head -n1)
set -a; . "$SQL_DIR/.env"; set +a

json_escape() { local s=$1; s=${s//\\/\\\\}; s=${s//\"/\\\"}; printf '%s' "$s"; }
body=$(printf '{"username":"%s","password":"%s","fullName":"%s","email":"%s"}' \
    "$(json_escape "$USERNAME")" "$(json_escape "$PASSWORD")" "$(json_escape "$FULLNAME")" "$(json_escape "$EMAIL")")

echo "==> Đăng ký tài khoản '$USERNAME'"
resp=$(curl -s -w '\n%{http_code}' -H 'Content-Type: application/json' -d "$body" \
    "http://127.0.0.1:$port/api/Auth/register" || true)
code=${resp##*$'\n'}
echo "HTTP $code: ${resp%$'\n'*}" | cut -c1-300
case "$code" in
    200|201) ;;
    000) die "Không gọi được backend ở cổng $port. Kiểm tra: systemctl status hrm-api" ;;
    *) echo "(Đăng ký không thành công, có thể do username/email đã tồn tại -> vẫn thử gán role.)" ;;
esac

echo "==> Gán role $ROLE cho '$USERNAME'"
tmp=$(mktemp)
sed -e "s|^DECLARE @username nvarchar(100) = N'.*';.*\$|DECLARE @username nvarchar(100) = N'$USERNAME';|" \
    -e "s|^DECLARE @role     nvarchar(100) = N'.*';.*\$|DECLARE @role     nvarchar(100) = N'$ROLE';|" \
    "$ASSIGN_SQL" > "$tmp"
grep -q "N'$USERNAME';" "$tmp" && grep -q "N'$ROLE';" "$tmp" || die "Không sửa được biến trong 03_assign_role.sql"
chmod 644 "$tmp"   # user 'mssql' trong container phải đọc được file
docker cp "$tmp" hrm-sqlserver:/tmp/03_assign_role.sql
rm -f "$tmp"
docker exec -e SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" hrm-sqlserver \
    /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b -f 65001 -d "$db" -i /tmp/03_assign_role.sql
echo "Xong. Đăng nhập bằng: $USERNAME"
