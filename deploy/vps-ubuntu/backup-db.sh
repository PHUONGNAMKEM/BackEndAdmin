#!/usr/bin/env bash
# Sao lưu database HRM ra /opt/hrm-sql/backups/<DB>_YYYYmmdd_HHMM.bak, giữ lại KEEP bản mới nhất.
#   sudo /opt/hrm-sql/backup-db.sh
# Chạy tự động mỗi ngày 2h sáng:
#   echo '0 2 * * * root /opt/hrm-sql/backup-db.sh' | sudo tee /etc/cron.d/hrm-backup
# Nên tải file .bak về máy khác định kỳ (scp / FastPanel File manager): VPS hỏng là mất cả backup.
# Khôi phục: RESTORE DATABASE [HRM] FROM DISK = N'/var/opt/mssql/backups/<file>.bak' WITH REPLACE
set -euo pipefail
SQL_DIR=/opt/hrm-sql
DB_NAME="${DB_NAME:-HRM}"
KEEP="${KEEP:-14}"

set -a; . "$SQL_DIR/.env"; set +a
file="${DB_NAME}_$(date +%Y%m%d_%H%M).bak"
docker exec -e SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" hrm-sqlserver \
    /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b \
    -Q "BACKUP DATABASE [$DB_NAME] TO DISK = N'/var/opt/mssql/backups/$file' WITH INIT, CHECKSUM"
ls -1t "$SQL_DIR/backups/${DB_NAME}_"*.bak 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm -f
echo "Đã sao lưu: $SQL_DIR/backups/$file"
