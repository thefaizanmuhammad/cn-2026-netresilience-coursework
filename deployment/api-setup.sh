#!/bin/bash
# Run as root on VM2 after uploading the source and installing dependencies.
set -euo pipefail
cd /opt/netresilience
if ! id netresilience >/dev/null 2>&1; then
  useradd --system --user-group --home-dir /opt/netresilience --shell /usr/sbin/nologin netresilience
fi
pg=/etc/postgresql/16/main
install -m 644 deployment/postgresql/lab.conf "$pg/conf.d/netresilience.conf"
if ! grep -q '^host netresilience netresilience ' "$pg/pg_hba.conf"; then
  cp -an "$pg/pg_hba.conf" "$pg/pg_hba.conf.before-lab"
  cat deployment/postgresql/pg_hba.lab.conf "$pg/pg_hba.conf.before-lab" > "$pg/pg_hba.conf"
fi
systemctl enable postgresql postgresql@16-main
systemctl restart postgresql@16-main
if [[ ! -f /etc/netresilience/api.env ]]; then
  venv/bin/python deployment/postgresql/bootstrap.py
fi
# systemd reads the root-only file and runs initialization as the service user.
for module in database models; do
  systemd-run --wait --pipe --collect -p User=netresilience -p WorkingDirectory=/opt/netresilience \
    -p EnvironmentFile=/etc/netresilience/api.env /opt/netresilience/venv/bin/python -B -m backend.app.$module
done
install -m 644 deployment/systemd/netresilience.service /etc/systemd/system/netresilience.service
systemctl daemon-reload
systemctl enable netresilience
systemctl restart netresilience
