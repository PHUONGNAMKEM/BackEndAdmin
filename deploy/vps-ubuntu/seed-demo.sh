#!/usr/bin/env bash
# Nạp hoặc gỡ DỮ LIỆU DEMO "công ty phần mềm ~50 nhân sự, 06–12/2026".
#   sudo bash deploy/vps-ubuntu/seed-demo.sh          # nạp (04_seed_demo_company.sql)
#   sudo bash deploy/vps-ubuntu/seed-demo.sh remove   # gỡ  (05_remove_demo_company.sql)
# Script luôn sao lưu database trước khi chạy. Toàn bộ SQL chạy trong 1 transaction:
# lỗi giữa chừng thì không ghi gì. Nạp lần 2 sẽ bị từ chối (đã có dữ liệu demo).
set -euo pipefail
die() { printf '\033[1;31m[x] %s\033[0m\n' "$*" >&2; exit 1; }
log() { printf '\033[1;32m==> %s\033[0m\n' "$*"; }
[ "$(id -u)" -eq 0 ] || die "Hãy chạy bằng sudo"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
case "${1:-seed}" in
    seed)   SQL="$REPO_DIR/04_seed_demo_company.sql" ;;
    remove) SQL="$REPO_DIR/05_remove_demo_company.sql" ;;
    *) die "Dùng: seed-demo.sh [seed|remove]" ;;
esac
[ -f "$SQL" ] || die "Không thấy $SQL"
ENV_FILE=/etc/hrm-api/hrm-api.env
SQL_DIR=/opt/hrm-sql
[ -f "$ENV_FILE" ] || die "Chưa có $ENV_FILE. Chạy setup-vps.sh trước."
db=$(sed -nE 's#^ConnectionStrings__Default=.*Database=([^;]+);.*#\1#p' "$ENV_FILE" | head -n1)
[ -n "$db" ] || die "Không đọc được tên database trong $ENV_FILE"
set -a; . "$SQL_DIR/.env"; set +a

log "Sao lưu database $db trước khi thay đổi"
DB_NAME="$db" "$SQL_DIR/backup-db.sh"

log "Chạy $(basename "$SQL") trên database $db (mất khoảng 10–60 giây)"
tmp=$(mktemp); cp "$SQL" "$tmp"; chmod 644 "$tmp"
docker cp "$tmp" hrm-sqlserver:/tmp/demo.sql
rm -f "$tmp"
docker exec -e SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" hrm-sqlserver \
    /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b -f 65001 -d "$db" -i /tmp/demo.sql
docker exec -u 0 hrm-sqlserver rm -f /tmp/demo.sql || true   # file do docker cp tạo thuộc root
log "Xong."
