#!/usr/bin/env bash
# First-time setup on a cloud server that has Docker. Run from this folder: ./install.sh
set -euo pipefail
cd "$(dirname "$0")"
umask 077
command -v docker >/dev/null || { echo "Install Docker first: https://docs.docker.com/engine/install/"; exit 1; }
[ ! -e data/config.yaml ] || { echo "Already installed. Use ./update.sh after changing the plugin."; exit 1; }

read -rp  "Your numeric Telegram ID (ask @userinfobot): " id
[[ $id =~ ^[0-9]+$ ]] || { echo "That should be digits only."; exit 1; }
read -rp  "OpenRouter model id with tool support (openrouter.ai/models): " model
[[ $model =~ ^[A-Za-z0-9._:/~-]+$ ]] || { echo "That does not look like a model id."; exit 1; }
read -rsp "Telegram bot token from @BotFather (hidden): " token; echo
[[ $token =~ ^[0-9]+:[A-Za-z0-9_-]+$ ]] || { echo "That does not look like a bot token."; exit 1; }
read -rsp "OpenRouter API key (hidden): " key; echo
[[ $key =~ ^[A-Za-z0-9_-]+$ ]] || { echo "That does not look like an API key."; exit 1; }

mkdir -p data/plugins
cp -r ../plugin/jyotish data/plugins/
cp SOUL.md data/SOUL.md
config=$(<config.yaml)
config=${config//YOUR_TELEGRAM_ID/$id}
printf '%s\n' "${config//YOUR_MODEL/$model}" > data/config.yaml
printf 'TELEGRAM_BOT_TOKEN=%s\nTELEGRAM_ALLOWED_USERS=%s\nTELEGRAM_HOME_CHANNEL=%s\nOPENROUTER_API_KEY=%s\n' \
  "$token" "$id" "$id" "$key" > data/.env

uid=$(id -u) gid=$(id -g)
if [ "$uid" = 0 ]; then uid=10000 gid=10000; chown -R 10000:10000 data; fi
printf 'HERMES_UID=%s\nHERMES_GID=%s\n' "$uid" "$gid" > .env

docker compose pull
docker compose run --rm -T hermes plugins enable jyotish </dev/null
docker compose up -d
echo "Started. Send your bot a message in Telegram. Logs: docker compose logs -f"
