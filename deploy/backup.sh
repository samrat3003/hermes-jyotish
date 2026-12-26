#!/usr/bin/env bash
# Archive every person's data. Birth details are personal: keep the archive private.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
mkdir -p backups
tar -czf "backups/jyotish-$(date +%Y%m%d-%H%M%S).tar.gz" -C data/plugin-data jyotish
ls -1t backups/jyotish-*.tar.gz | tail -n +15 | xargs -r rm --
