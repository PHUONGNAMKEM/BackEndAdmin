#!/usr/bin/env bash
# =====================================================================
# Cài đặt / cập nhật backend HRM (DeTaiNhanSu: .NET 9 + SQL Server) trên VPS Ubuntu.
#   - Ubuntu 20.04 / 22.04 / 24.04, CPU x86_64, RAM >= 4GB.
#   - Dùng chung được với FastPanel (không đụng tới nginx/MySQL/PHP của FastPanel).
#
# Cách dùng (đứng trong thư mục repo DeTaiQuanLyNhanSu đã clone):
#   sudo bash deploy/vps-ubuntu/setup-vps.sh
#
# Chạy lại đúng lệnh này mỗi lần cập nhật code (sau git pull). Những thứ được GIỮ NGUYÊN:
# database, mật khẩu, file cấu hình /etc/hrm-api/hrm-api.env, avatar/PDF đã upload.
#
# Biến tuỳ chọn (chỉ có tác dụng ở lần cài đầu tiên, khi chưa có file cấu hình):
#   FRONTEND_URL  mặc định https://hrm.frontend.ifanit.io.vn  (CORS + link trong email)
#   APP_PORT      mặc định 5246  (FastPanel reverse proxy trỏ vào http://127.0.0.1:APP_PORT)
#   DB_NAME       mặc định HRM
#   SQL_PORT      mặc định 1433  (cổng SQL Server trên 127.0.0.1; đổi nếu máy đã có dịch vụ khác dùng 1433)
#   ví dụ: sudo FRONTEND_URL=https://hrm.example.com bash deploy/vps-ubuntu/setup-vps.sh
# =====================================================================
set -Eeuo pipefail

FRONTEND_URL="${FRONTEND_URL:-https://hrm.frontend.ifanit.io.vn}"
FRONTEND_URL="${FRONTEND_URL%/}"
APP_PORT="${APP_PORT:-5246}"
DB_NAME="${DB_NAME:-HRM}"

APP_DIR=/opt/hrm-api
APP_HOME=/var/lib/hrm-api
APP_USER=hrm
ENV_DIR=/etc/hrm-api
ENV_FILE=$ENV_DIR/hrm-api.env
SQL_DIR=/opt/hrm-sql
SQL_CONTAINER=hrm-sqlserver
DOTNET_DIR=/usr/share/dotnet

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
PROJECT="$REPO_DIR/DeTaiNhanSu/DeTaiNhanSu.csproj"

log()  { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m[!] %s\033[0m\n' "$*"; }
die()  { printf '\033[1;31m[x] %s\033[0m\n' "$*" >&2; exit 1; }
trap 'die "Lỗi ở dòng $LINENO (lệnh: $BASH_COMMAND). Xem thông báo phía trên."' ERR

# ---------- Kiểm tra ----------
[ "$(id -u)" -eq 0 ] || die "Hãy chạy bằng sudo: sudo bash $0"
[ "$(uname -m)" = "x86_64" ] || die "SQL Server chỉ chạy trên CPU x86_64. VPS ARM (Hetzner CAX) không dùng được."
[ -f "$PROJECT" ] || die "Không thấy $PROJECT. Hãy chạy script từ trong repo DeTaiQuanLyNhanSu."
for f in 00_create_schema.sql 02_seed_roles_permissions.sql; do
    [ -f "$REPO_DIR/$f" ] || die "Thiếu $REPO_DIR/$f"
done
[[ "$DB_NAME" =~ ^[A-Za-z0-9_]+$ ]] || die "DB_NAME chỉ được chứa chữ, số, dấu _"
[[ "$APP_PORT" =~ ^[0-9]+$ ]] || die "APP_PORT phải là số"
mem_mb=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
[ "$mem_mb" -ge 3000 ] || warn "RAM chỉ có ${mem_mb}MB. SQL Server cần tối thiểu 2GB, nên dùng VPS >= 4GB."

# ---------- 1. Gói hệ thống ----------
log "1/7 Cài các gói hệ thống (font cho PDF tiếng Việt, ICU cho múi giờ, ...)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y --no-install-recommends \
    ca-certificates curl git rsync openssl tzdata libicu-dev \
    fontconfig fonts-liberation fonts-dejavu-core

if [ "$(swapon --noheadings | wc -l)" -eq 0 ] && [ ! -e /swapfile ]; then
    log "Tạo swap 2GB (tránh thiếu RAM khi build trên VPS 4GB)"
    fallocate -l 2G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=2048
    chmod 600 /swapfile
    mkswap /swapfile >/dev/null
    swapon /swapfile
    grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# ---------- 2. Docker ----------
log "2/7 Cài Docker (để chạy SQL Server)"
if ! command -v docker >/dev/null 2>&1; then
    curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
    sh /tmp/get-docker.sh
fi
systemctl enable --now docker >/dev/null 2>&1 || true
if ! docker compose version >/dev/null 2>&1; then
    apt-get install -y docker-compose-plugin || apt-get install -y docker-compose-v2
fi
docker compose version

# ---------- 3. .NET 9 SDK ----------
log "3/7 Cài .NET 9 SDK vào $DOTNET_DIR"
if [ ! -x "$DOTNET_DIR/dotnet" ] || ! "$DOTNET_DIR/dotnet" --list-sdks 2>/dev/null | grep -q '^9\.'; then
    curl -fsSL https://dot.net/v1/dotnet-install.sh -o /tmp/dotnet-install.sh
    bash /tmp/dotnet-install.sh --channel 9.0 --install-dir "$DOTNET_DIR"
fi
DOTNET="$DOTNET_DIR/dotnet"
export DOTNET_ROOT="$DOTNET_DIR" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
[ -e /usr/bin/dotnet ] || ln -s "$DOTNET" /usr/bin/dotnet
echo ".NET SDK $("$DOTNET" --version)"

# ---------- 4. SQL Server ----------
log "4/7 Chạy SQL Server 2022 Express trong Docker (chỉ nghe ở 127.0.0.1)"
mkdir -p "$SQL_DIR/backups"
chown 10001:0 "$SQL_DIR/backups"          # user 'mssql' bên trong container
cp "$SCRIPT_DIR/docker-compose.yml" "$SQL_DIR/docker-compose.yml"
install -m 755 "$SCRIPT_DIR/backup-db.sh" "$SQL_DIR/backup-db.sh"
if [ ! -f "$SQL_DIR/.env" ]; then
    (
        umask 077
        echo "MSSQL_SA_PASSWORD=Hrm-$(openssl rand -hex 12)-Sa"
        echo "HRM_APP_DB_PASSWORD=Hrm-$(openssl rand -hex 12)-App"
        echo "SQL_PORT=${SQL_PORT:-1433}"
    ) > "$SQL_DIR/.env"
fi
chmod 600 "$SQL_DIR/.env"
set -a; . "$SQL_DIR/.env"; set +a
SQL_PORT="${SQL_PORT:-1433}"
[[ "$SQL_PORT" =~ ^[0-9]+$ ]] || die "SQL_PORT phải là số"
(cd "$SQL_DIR" && docker compose up -d)

SQLCMD_BIN=/opt/mssql-tools18/bin/sqlcmd
run_sql() {
    docker exec -e SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" "$SQL_CONTAINER" \
        "$SQLCMD_BIN" -S localhost -U sa -C -b "$@"
}
printf 'Đợi SQL Server khởi động'
ready=0
for _ in $(seq 1 90); do
    if run_sql -Q "SELECT 1" >/dev/null 2>&1; then ready=1; break; fi
    printf '.'; sleep 2
done
echo
[ "$ready" = 1 ] || die "SQL Server không khởi động được. Xem log: docker logs $SQL_CONTAINER"

# ---------- 5. Database ----------
log "5/7 Database $DB_NAME"
db_exists=$(run_sql -h -1 -W -Q "SET NOCOUNT ON; SELECT COUNT(*) FROM sys.databases WHERE name = N'$DB_NAME'" | tr -d '[:space:]')
if [ "$db_exists" = "0" ]; then
    echo "Chưa có database -> tạo mới từ 00_create_schema.sql + 02_seed_roles_permissions.sql"
    run_sql -Q "CREATE DATABASE [$DB_NAME]"
    docker cp "$REPO_DIR/00_create_schema.sql" "$SQL_CONTAINER:/tmp/00_create_schema.sql"
    docker cp "$REPO_DIR/02_seed_roles_permissions.sql" "$SQL_CONTAINER:/tmp/02_seed_roles_permissions.sql"
    if ! run_sql -d "$DB_NAME" -f 65001 -i /tmp/00_create_schema.sql >/tmp/hrm-schema.log 2>&1 \
       || ! run_sql -d "$DB_NAME" -f 65001 -i /tmp/02_seed_roles_permissions.sql; then
        tail -n 20 /tmp/hrm-schema.log || true
        run_sql -Q "ALTER DATABASE [$DB_NAME] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [$DB_NAME];" || true
        die "Tạo schema thất bại (đã xoá DB dở dang). Xem lỗi phía trên."
    fi
    echo "Đã tạo schema + dữ liệu mặc định (role, quyền, system user, phòng ban/chức vụ mặc định)."
else
    echo "Database $DB_NAME đã có -> giữ nguyên dữ liệu."
fi
# Login riêng cho app (không dùng sa)
run_sql -Q "IF SUSER_ID(N'hrm_app') IS NULL CREATE LOGIN [hrm_app] WITH PASSWORD = N'$HRM_APP_DB_PASSWORD';" >/dev/null
run_sql -d "$DB_NAME" -Q "IF USER_ID(N'hrm_app') IS NULL CREATE USER [hrm_app] FOR LOGIN [hrm_app]; ALTER ROLE db_owner ADD MEMBER [hrm_app];" >/dev/null

# ---------- 6. Build + copy app ----------
log "6/7 Build backend từ source (dotnet publish)"
BUILD_OUT=$(mktemp -d)
"$DOTNET" publish "$PROJECT" -c Release -o "$BUILD_OUT" --nologo
id -u "$APP_USER" >/dev/null 2>&1 || \
    useradd --system --home-dir "$APP_HOME" --create-home --shell /usr/sbin/nologin "$APP_USER"
mkdir -p "$APP_DIR" "$APP_HOME"
# --delete để bỏ file cũ, nhưng BẢO VỆ file người dùng upload / cấu hình đặt tay.
rsync -a --delete \
    --filter='P /wwwroot/uploads/' \
    --filter='P /wwwroot/reports/' \
    --filter='P /appsettings.json' \
    --filter='P /appsettings.Production.json' \
    --filter='P *firebase-adminsdk*.json' \
    "$BUILD_OUT/" "$APP_DIR/"
rm -rf "$BUILD_OUT"
mkdir -p "$APP_DIR/wwwroot/uploads/avatars" "$APP_DIR/wwwroot/reports"
chown -R "$APP_USER:$APP_USER" "$APP_DIR" "$APP_HOME"

# ---------- 7. Cấu hình + service ----------
log "7/7 Cấu hình và chạy service hrm-api"
mkdir -p "$ENV_DIR"
if [ ! -f "$ENV_FILE" ]; then
    JWT_KEY=$(openssl rand -base64 64 | tr -d '\n')
    cat > "$ENV_FILE" <<EOF
# Cấu hình backend HRM (thay cho appsettings.json). Sửa xong chạy: sudo systemctl restart hrm-api
# Mỗi dòng KEY=VALUE; dấu __ thay cho dấu : (Smtp__Host = Smtp:Host). Không dùng ký tự " \$ \\ trong giá trị.
ASPNETCORE_ENVIRONMENT=Production
ASPNETCORE_URLS=http://127.0.0.1:$APP_PORT
# Đứng sau FastPanel (nginx) / Cloudflare: nhận IP thật + https từ proxy
ASPNETCORE_FORWARDEDHEADERS_ENABLED=true
App__ForceHttpsScheme=true
TZ=Asia/Ho_Chi_Minh

ConnectionStrings__Default=Server=127.0.0.1,$SQL_PORT;Database=$DB_NAME;User ID=hrm_app;Password=$HRM_APP_DB_PASSWORD;TrustServerCertificate=True;Connect Timeout=30

Jwt__Issuer=hrm-api
Jwt__Audience=hrm-clients
Jwt__Key=$JWT_KEY
Jwt__AccessTokenMinutes=10080
Jwt__RefreshTokenDays=7

App__FrontendUrl=$FRONTEND_URL
Cors__AllowedOrigins__0=$FRONTEND_URL

# Email. Hetzner chặn cổng 25 và 465 => dùng cổng 587.
# Gmail: bật xác minh 2 bước rồi tạo "App password" (16 ký tự, viết liền không dấu cách).
Smtp__Host=smtp.gmail.com
Smtp__Port=587
Smtp__User=
Smtp__Pass=
Smtp__FromEmail=
Smtp__DisplayName=HRM System
# Không gửi mail tới các domain này (vd. email nhân viên demo). Phân cách bằng dấu phẩy.
Smtp__SuppressRecipientDomains=example.com

# Domain email công ty (dùng trong email thông báo, PDF). Để trống = giá trị mặc định trong code.
Company__EmailDomain=

ContractMaintenance__PeriodMinutes=15
ContractMaintenance__NotifyWithinDays=30
ContractMaintenance__RunStatusAt=02:00
ContractMaintenance__RunMailAt=03:00
ContractMaintenance__HrmUrl=$FRONTEND_URL
ContractMaintenance__HelpEmail=support@example.com
ContractMaintenance__CompanyName=Your Company
ContractMaintenance__CompanyAddress=Your Address
ContractMaintenance__UseSqlDistributedLock=true

# Push notification cho app mobile (tuỳ chọn): đặt file service account JSON của Firebase vào đường dẫn này.
Firebase__CredentialsPath=$ENV_DIR/firebase-adminsdk.json
EOF
    echo "Đã tạo $ENV_FILE (JWT key ngẫu nhiên, chuỗi kết nối DB)."
else
    echo "Giữ nguyên $ENV_FILE."
fi
chown root:"$APP_USER" "$ENV_DIR" "$ENV_FILE"
chmod 750 "$ENV_DIR"
chmod 640 "$ENV_FILE"
if [ -f "$ENV_DIR/firebase-adminsdk.json" ]; then
    chown root:"$APP_USER" "$ENV_DIR/firebase-adminsdk.json"
    chmod 640 "$ENV_DIR/firebase-adminsdk.json"
fi

sed "s#__DOTNET__#$DOTNET#g" "$SCRIPT_DIR/hrm-api.service" > /etc/systemd/system/hrm-api.service
systemctl daemon-reload
systemctl enable hrm-api >/dev/null 2>&1
systemctl restart hrm-api

port=$(sed -nE 's#^ASPNETCORE_URLS=.*:([0-9]+).*#\1#p' "$ENV_FILE" | head -n1)
printf 'Đợi backend khởi động'
code=000
for _ in $(seq 1 60); do
    code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/api/Auth/me" || true)
    [ "$code" != "000" ] && break
    printf '.'; sleep 2
done
echo
if [ "$code" = "000" ]; then
    journalctl -u hrm-api -n 60 --no-pager || true
    die "Backend không phản hồi ở http://127.0.0.1:$port. Xem log phía trên (journalctl -u hrm-api -f)."
fi

trap - ERR
cat <<EOF

$(printf '\033[1;32m')Backend đã chạy ở http://127.0.0.1:$port (chỉ nội bộ, /api/Auth/me trả về $code).$(printf '\033[0m')

Việc tiếp theo:
  1) FastPanel: tạo site cho domain API (vd hrm-api.ifanit.io.vn), Settings -> Backend
     -> "Reverse proxy" -> http://127.0.0.1:$port, rồi cấp chứng chỉ Let's Encrypt.
  2) Tạo tài khoản (1 Admin + 1 HR):
       sudo bash $SCRIPT_DIR/create-account.sh admin 'MatKhauManh@123' Admin
       sudo bash $SCRIPT_DIR/create-account.sh hr    'MatKhauManh@123' HR
  3) Điền SMTP trong $ENV_FILE rồi: sudo systemctl restart hrm-api
  4) Sao lưu DB hằng ngày lúc 2h sáng (khuyên dùng), file .bak nằm ở $SQL_DIR/backups:
       echo '0 2 * * * root $SQL_DIR/backup-db.sh' | sudo tee /etc/cron.d/hrm-backup

Lệnh hay dùng:
  journalctl -u hrm-api -f              # xem log backend
  sudo systemctl restart hrm-api        # khởi động lại backend
  docker logs hrm-sqlserver --tail 50   # log SQL Server
  Mật khẩu sa của SQL Server: $SQL_DIR/.env
EOF
