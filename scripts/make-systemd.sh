#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

app_dir="${APP_DIR:-$(pwd)}"
app_user="${APP_USER:-$(id -un)}"
app_group="${APP_GROUP:-$(id -gn)}"
unit=probplots-web.service
cat > "$unit" <<UNIT
[Unit]
Description=probplots-web (FastAPI)
After=network.target

[Service]
Type=simple
WorkingDirectory=${app_dir}
Environment=OPENBLAS_NUM_THREADS=1
ExecStart=${app_dir}/.venv/bin/uvicorn app.api:app --host 127.0.0.1 --port 5009
Restart=always
RestartSec=2
User=${app_user}
Group=${app_group}

[Install]
WantedBy=multi-user.target
UNIT

sudo /usr/bin/install -m 0644 "$unit" "/etc/systemd/system/$unit"
sudo /usr/bin/systemctl daemon-reload
sudo /usr/bin/systemctl enable --now "$unit"
sudo /usr/bin/systemctl status --no-pager "$unit" || true
