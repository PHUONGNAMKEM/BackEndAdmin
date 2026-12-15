#!/usr/bin/env bash
# Bản dùng thử công khai của HRM: tài khoản demo_hr, chỉ xem, chạy trên database riêng HRM_DEMO.
#   bash deploy/vps-ubuntu/setup-demo-db.sh           # cài hoặc cài lại từ đầu
#   bash deploy/vps-ubuntu/setup-demo-db.sh refresh   # chỉ tạo lại dữ liệu mẫu theo ngày hôm nay (cron gọi mỗi đêm)
#
# Với database thật, script chỉ làm đúng một việc: khoá tài khoản demo_hr nếu tài khoản đó còn nằm trong ấy.
set -euo pipefail

DEMO_DB=HRM_DEMO
DEMO_USER=demo_hr
DB_LOGIN=hrm_demo                     # chỉ có quyền đọc HRM_DEMO, không vào được database thật
ENV_FILE=/etc/hrm-api/hrm-api.env
SQL_DIR=/opt/hrm-sql
CONTAINER=hrm-sqlserver
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"

log() { printf '\033[1;32m==> %s\033[0m\n' "$*"; }
die() { printf '\033[1;31m[x] %s\033[0m\n' "$*" >&2; exit 1; }
[ "$(id -u)" -eq 0 ] || die "Hãy chạy bằng root"
[ -f "$ENV_FILE" ] || die "Chưa có $ENV_FILE. Chạy setup-vps.sh trước."
for f in 00_create_schema.sql 02_seed_roles_permissions.sql 06_seed_public_demo.sql; do
    [ -f "$REPO_DIR/$f" ] || die "Thiếu $REPO_DIR/$f"
done
set -a; . "$SQL_DIR/.env"; set +a

main_db=$(sed -nE 's#^ConnectionStrings__Default=.*Database=([^;]+);.*#\1#p' "$ENV_FILE" | head -n1)
[ -n "$main_db" ] || die "Không đọc được tên database thật trong $ENV_FILE"
[ "$main_db" != "$DEMO_DB" ] || die "Database thật đang tên $DEMO_DB. Dừng."

run_sql() {
    docker exec -e SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" "$CONTAINER" \
        /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b -f 65001 "$@"
}
run_file() {
    local tmp; tmp=$(mktemp); cp "$REPO_DIR/$1" "$tmp"; chmod 644 "$tmp"   # user 'mssql' trong container phải đọc được
    docker cp "$tmp" "$CONTAINER:/tmp/hrm-demo.sql" >/dev/null; rm -f "$tmp"
    run_sql -d "$DEMO_DB" -i /tmp/hrm-demo.sql
    docker exec -u 0 "$CONTAINER" rm -f /tmp/hrm-demo.sql || true
}

if [ "${1:-}" = "refresh" ]; then
    run_file 06_seed_public_demo.sql
    exit 0
fi

log "1/4 Tạo database $DEMO_DB và dữ liệu mẫu"
run_sql -Q "IF DB_ID(N'$DEMO_DB') IS NOT NULL BEGIN ALTER DATABASE [$DEMO_DB] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [$DEMO_DB]; END; CREATE DATABASE [$DEMO_DB];"
run_sql -Q "ALTER DATABASE [$DEMO_DB] SET RECOVERY SIMPLE;"
run_file 00_create_schema.sql >/dev/null
run_file 02_seed_roles_permissions.sql >/dev/null
run_file 06_seed_public_demo.sql

log "2/4 Tạo quyền chỉ đọc cho $DB_LOGIN"
db_password="Hrm-$(openssl rand -hex 16)-Demo"
run_sql -Q "IF SUSER_ID(N'$DB_LOGIN') IS NULL CREATE LOGIN [$DB_LOGIN] WITH PASSWORD = N'$db_password'; ELSE ALTER LOGIN [$DB_LOGIN] WITH PASSWORD = N'$db_password';"
# Ngoài đọc, chỉ cho ghi giờ đăng nhập và phiên đăng nhập
run_sql -d "$DEMO_DB" -Q "CREATE USER [$DB_LOGIN] FOR LOGIN [$DB_LOGIN]; ALTER ROLE db_datareader ADD MEMBER [$DB_LOGIN]; GRANT UPDATE ON Users (LastLoginAt, RefreshToken, RefreshTokenExpire) TO [$DB_LOGIN];"

log "3/4 Khoá tài khoản $DEMO_USER cũ trong database thật (nếu có)"
run_sql -d "$main_db" -Q "SET NOCOUNT ON; SET QUOTED_IDENTIFIER ON; UPDATE Users SET Status = N'locked', RefreshToken = NULL WHERE UserName = N'$DEMO_USER';"

log "4/4 Cấu hình và khởi động lại hrm-api"
server=$(sed -nE 's#^ConnectionStrings__Default=.*Server=([^;]+);.*#\1#p' "$ENV_FILE" | head -n1)
cp -p "$ENV_FILE" "$ENV_FILE.bak"
sed -i -E '/^(ConnectionStrings__Demo|Demo__ReadOnlyUsernames)=/d' "$ENV_FILE"
printf '\nDemo__ReadOnlyUsernames=%s\nConnectionStrings__Demo=Server=%s;Database=%s;User ID=%s;Password=%s;TrustServerCertificate=True;Connect Timeout=30\n' \
    "$DEMO_USER" "$server" "$DEMO_DB" "$DB_LOGIN" "$db_password" >> "$ENV_FILE"
echo "20 0 * * * root bash $SCRIPT_DIR/setup-demo-db.sh refresh >/var/log/hrm-demo.log 2>&1" > /etc/cron.d/hrm-demo
systemctl restart hrm-api

port=$(sed -nE 's#^ASPNETCORE_URLS=.*:([0-9]+).*#\1#p' "$ENV_FILE" | head -n1)
for _ in $(seq 1 45); do
    code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/api/Auth/me" || true)
    [ "$code" = 401 ] && { log "Xong. Tài khoản $DEMO_USER đã dùng dữ liệu mẫu."; exit 0; }
    sleep 2
done
die "hrm-api chưa phản hồi. Xem: journalctl -u hrm-api -n 60 (cấu hình trước khi sửa: $ENV_FILE.bak)"
