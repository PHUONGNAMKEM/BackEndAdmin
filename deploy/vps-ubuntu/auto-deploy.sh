#!/usr/bin/env bash
# =====================================================================
# Tự cập nhật backend HRM khi có code mới trên GitHub (gọi từ GitHub Actions qua SSH).
#
#   1. git pull nhánh master (chỉ fast-forward)
#   2. dotnet publish -> chép vào /opt/hrm-api (giữ file upload, cấu hình)
#   3. restart hrm-api, kiểm tra API phản hồi
#   4. Lỗi ở bước 2-3 -> tự trả lại bản đang chạy trước đó
#
# Không đụng database, file env, nginx. Những thay đổi đó vẫn chạy tay:
#   FRONTEND_URL=https://hrm.frontend.ifanit.io.vn bash deploy/vps-ubuntu/setup-vps.sh
#
# Chạy tay để thử:  bash /root/hrm-src/deploy/vps-ubuntu/auto-deploy.sh
# Ép build lại dù không có commit mới:  FORCE=1 bash .../auto-deploy.sh
# Log mỗi lần chạy: /var/log/hrm-deploy.log
# =====================================================================
set -Eeuo pipefail

REPO_DIR=/root/hrm-src
BRANCH=master
APP_DIR=/opt/hrm-api
PREV_DIR=/opt/hrm-api.prev
APP_USER=hrm
ENV_FILE=/etc/hrm-api/hrm-api.env
DOTNET=/usr/share/dotnet/dotnet
LOG=/var/log/hrm-deploy.log
REV_FILE=/var/lib/hrm-deploy.rev   # commit đã deploy thành công gần nhất
SELF="$REPO_DIR/deploy/vps-ubuntu/auto-deploy.sh"

export DOTNET_ROOT=/usr/share/dotnet DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 HOME=/root

say() { printf '[%s] %s\n' "$(date '+%F %T')" "$*"; }
die() { say "LỖI: $*"; exit 1; }

# ---- Lần chạy đầu: khoá + ghi log + git pull, rồi chạy lại bản script MỚI vừa pull ----
if [ -z "${HRM_DEPLOY_STAGE:-}" ]; then
    [ "$(id -u)" -eq 0 ] || die "Cần chạy bằng root."
    exec 9>/run/hrm-deploy.lock
    flock -n 9 || die "Đang có một lần deploy khác chạy. Thử lại sau."
    exec > >(tee -a "$LOG") 2>&1
    say "===== Bắt đầu deploy ====="
    cd "$REPO_DIR" || die "Không thấy $REPO_DIR"
    OLD_REV=$(git rev-parse HEAD)
    git fetch --quiet origin "$BRANCH"
    NEW_REV=$(git rev-parse "origin/$BRANCH")
    if [ "$NEW_REV" = "$(cat "$REV_FILE" 2>/dev/null || true)" ] && [ -z "${FORCE:-}" ]; then
        say "Commit ${NEW_REV:0:7} đã được deploy rồi. Bỏ qua (FORCE=1 để ép chạy lại)."
        exit 0
    fi
    git merge --ff-only --quiet "origin/$BRANCH" \
        || die "Không fast-forward được: thư mục $REPO_DIR có sửa tay hoặc lịch sử bị viết lại. Xem 'git status'."
    say "Code: ${OLD_REV:0:7} -> ${NEW_REV:0:7}  $(git log -1 --format='%s')"
    CHANGED=$(git diff --name-only "$OLD_REV" "$NEW_REV" || true)
    if printf '%s\n' "$CHANGED" | grep -qE '\.sql$|^deploy/vps-ubuntu/(setup-vps\.sh|hrm-api\.service|docker-compose\.yml)$'; then
        say "CHÚ Ý: commit có sửa file SQL hoặc cấu hình cài đặt. Script này KHÔNG áp dụng chúng."
        say "       Nếu cần, SSH vào chạy: cd $REPO_DIR && FRONTEND_URL=https://hrm.frontend.ifanit.io.vn bash deploy/vps-ubuntu/setup-vps.sh"
    fi
    export HRM_DEPLOY_STAGE=build
    exec bash "$SELF"
fi

# ---- Lần chạy thứ hai (script mới): build + thay app + kiểm tra ----
cd "$REPO_DIR"
[ -x "$DOTNET" ] || die "Không thấy .NET ở $DOTNET. Chạy setup-vps.sh trước."

BUILD_OUT=$(mktemp -d /tmp/hrm-build.XXXXXX)
trap 'rm -rf "$BUILD_OUT"' EXIT

say "Build (dotnet publish)..."
"$DOTNET" publish DeTaiNhanSu/DeTaiNhanSu.csproj -c Release -o "$BUILD_OUT" --nologo -v q \
    || die "Build lỗi. App đang chạy vẫn giữ nguyên bản cũ."

# Giữ lại bản đang chạy để quay về nếu bản mới lỗi (không chép file upload cho nhẹ).
say "Lưu bản đang chạy vào $PREV_DIR"
mkdir -p "$PREV_DIR"
rsync -a --delete --exclude '/wwwroot/uploads/' --exclude '/wwwroot/reports/' "$APP_DIR/" "$PREV_DIR/"

# Giống bước 6 của setup-vps.sh: --delete nhưng BẢO VỆ file upload / cấu hình đặt tay.
sync_app() {
    rsync -a --delete \
        --filter='P /wwwroot/uploads/' \
        --filter='P /wwwroot/reports/' \
        --filter='P /appsettings.json' \
        --filter='P /appsettings.Production.json' \
        --filter='P *firebase-adminsdk*.json' \
        "$1/" "$APP_DIR/"
    mkdir -p "$APP_DIR/wwwroot/uploads/avatars" "$APP_DIR/wwwroot/reports"
    chown -R "$APP_USER:$APP_USER" "$APP_DIR"
}

health() {
    local port code
    port=$(sed -nE 's#^ASPNETCORE_URLS=.*:([0-9]+).*#\1#p' "$ENV_FILE" | head -n1)
    port=${port:-5246}
    for _ in $(seq 1 45); do
        code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$port/api/Auth/me" || true)
        # Chưa đăng nhập -> 401 là app đã chạy bình thường.
        case "$code" in 401|200) say "API phản hồi $code"; return 0 ;; esac
        sleep 2
    done
    say "API không phản hồi đúng (mã cuối: ${code:-000})"
    return 1
}

say "Thay app mới và khởi động lại hrm-api"
sync_app "$BUILD_OUT"
systemctl restart hrm-api

if health; then
    git rev-parse HEAD > "$REV_FILE"
    say "===== Deploy THÀNH CÔNG: $(git log -1 --format='%h %s') ====="
    exit 0
fi

say "Bản mới lỗi -> quay về bản trước"
journalctl -u hrm-api -n 40 --no-pager || true
sync_app "$PREV_DIR"
systemctl restart hrm-api
if health; then
    die "Deploy THẤT BẠI, đã quay về bản cũ (app vẫn chạy). Code trong $REPO_DIR là bản mới: sửa lỗi rồi push lại."
fi
die "Deploy THẤT BẠI và bản cũ cũng không chạy. SSH vào xem: journalctl -u hrm-api -n 100"
