#!/usr/bin/env bash
# Copy a changed plugin or SOUL.md into the running bot. People's saved data is not touched.
set -euo pipefail
cd "$(dirname "$0")"
./backup.sh || echo "No data to back up yet."
rm -rf data/plugins/jyotish
cp -r ../plugin/jyotish data/plugins/
cp SOUL.md data/SOUL.md
if [ "$(id -u)" = 0 ]; then chown -R 10000:10000 data/plugins/jyotish data/SOUL.md; fi
docker compose restart
