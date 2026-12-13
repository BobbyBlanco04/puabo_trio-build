#!/usr/bin/env bash
# Jetson Orin Nano Super deployment target. RUN ON THE JETSON (aarch64/JetPack).
set -euo pipefail
if [ "$(uname -m)" != "aarch64" ] && [ "${N3X_FORCE:-0}" != "1" ]; then
  echo "REFUSED: not aarch64 (Jetson). Set N3X_FORCE=1 to override." 1>&2; exit 1
fi
SRC="${1:-$(pwd)}"; DEST="${N3X_DEST:-/opt/n3xus_ultra}"; SVC=/etc/systemd/system/n3xus-ultra.service
sudo mkdir -p "$DEST"; sudo cp -a "$SRC"/. "$DEST"/
python3 -m venv "$DEST/.venv"; "$DEST/.venv/bin/pip" install --quiet --upgrade pip
"$DEST/.venv/bin/python" "$DEST/deploy/cuda/detect.py" | tee "$DEST/gpu_report.json"
sudo tee "$SVC" >/dev/null <<'UNIT'
[Unit]
Description=N3XUS ULTRA orchestrator (Jetson Orin Nano Super)
After=network-online.target
[Service]
Type=simple
WorkingDirectory=/opt/n3xus_ultra
ExecStart=/opt/n3xus_ultra/.venv/bin/python -m n3xus.selftest
Restart=on-failure
RestartSec=5
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload; sudo systemctl enable --now n3xus-ultra.service
echo "installed. status: systemctl status n3xus-ultra"
