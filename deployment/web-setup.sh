#!/bin/bash
# Run from ~/nr-stage on VM1 after SCP of dist/ and the lab site.
set -euo pipefail
test -f dist/index.html
getent hosts api.lab.local | grep -F '192.168.40.20 '
install -d -m 755 /var/www/app
cp -r dist/. /var/www/app/
chown -R root:root /var/www/app
chmod -R u=rwX,go=rX /var/www/app
install -m 644 lab /etc/nginx/sites-available/lab
cd /etc/nginx/sites-enabled
if [[ "$(readlink -f default)" == /etc/nginx/sites-available/default ]]; then
  unlink default
fi
ln -sfn /etc/nginx/sites-available/lab lab
nginx -t
systemctl enable --now nginx
systemctl reload nginx
