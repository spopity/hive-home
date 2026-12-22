#!/usr/bin/env bash
# Install or update the start page; run as root from /opt/hive-home.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
[[ $EUID -eq 0 && $PWD == /opt/hive-home ]] || { echo "run as root from /opt/hive-home" >&2; exit 1; }
[[ -f links.json ]] || { cp links.example.json links.json; echo "made links.json from the example: put your own links in it"; }
python3 -c 'import json, hivehome.status as s; s.load("links.json")' || { echo "links.json has a mistake" >&2; exit 1; }
id hivehome >/dev/null 2>&1 || useradd --system --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin hivehome
chmod -R a+rX hivehome static links.json
install -m 644 hive-home.service /etc/systemd/system/hive-home.service
systemctl daemon-reload
systemctl enable --quiet hive-home
systemctl restart hive-home
for _ in $(seq 15); do curl -fsS http://127.0.0.1/healthz 2>/dev/null && { echo; exit 0; }; sleep 1; done
echo "not answering; see: journalctl -u hive-home -n 50" >&2; exit 1
