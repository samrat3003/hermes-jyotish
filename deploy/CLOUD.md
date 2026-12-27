# Run the bot on Hermes Cloud

Use this instead of `install.sh`. Hermes Cloud runs the server for you, so there is no Docker or Linux to manage.

Status: the settings and the Git install below were tried on a local copy of Hermes, not on a Hermes Cloud machine.

## 1. Put the code on GitHub

Create a repository called `hermes-jyotish` and upload the contents of this folder, with README.md at the top level.
It holds no personal data or keys. A public repository is simplest. For a private one, Hermes also needs a
`GITHUB_TOKEN` that can read it.

## 2. Create the cloud agent

Go to https://portal.nousresearch.com/cloud, sign in and create an agent. Give this bot its own agent: the settings below
change how the whole agent behaves. Choose a model that supports tool calling.

## 3. Install the plugin

Open the agent's web page, then its terminal, and run this with your GitHub name in place of YOUR_GITHUB_NAME:

    hermes plugins install YOUR_GITHUB_NAME/hermes-jyotish/plugin/jyotish --enable --yes-deps

## 4. Apply the settings

Do not copy `config.yaml` over the cloud agent's own file: that would erase its Nous settings. Run these instead, with
your numeric Telegram ID in place of YOUR_TELEGRAM_ID:

    hermes config set plugins.isolation in_process
    hermes config set platform_toolsets.telegram '[jyotish, clarify]'
    hermes config set platform_toolsets.cron '[jyotish]'
    hermes config set tools.tool_search.enabled off
    hermes config set memory.memory_enabled false
    hermes config set memory.user_profile_enabled false
    hermes config set group_sessions_per_user true
    hermes config set platforms.telegram.extra.unauthorized_dm_behavior pair
    hermes config set platforms.telegram.extra.allow_admin_from '["YOUR_TELEGRAM_ID"]'
    hermes config set platforms.telegram.extra.user_allowed_commands '[people, kundli, kaal, new, stop]'
    hermes config set TELEGRAM_ALLOWED_USERS YOUR_TELEGRAM_ID
    hermes config set TELEGRAM_HOME_CHANNEL YOUR_TELEGRAM_ID

The two `platform_toolsets` lines matter most: they stop Telegram users reaching the agent's terminal and files.

## 5. Set the personality

In the agent's SOUL editor, replace everything with the text of `deploy/SOUL.md`.

## 6. Connect Telegram

Create a bot with @BotFather. Add its token on the agent's Messaging or Channels page, not in a chat. Restart the gateway.

## 7. Check it

1. Send `/people`. It should say that no one is saved yet.
2. Create a profile, then ask for a daily brief.
3. Schedule a brief a few minutes ahead and confirm that it arrives. Cloud agents use a different scheduler from a
   self-hosted one, so this is the step most worth checking.
4. Message the bot from a second account. It should get a pairing code. Approve it on the Pairing page, or with
   `hermes pairing approve telegram CODE`.

## Good to know

- An agent with its own Telegram bot token must keep listening, so expect it to run, and be billed, all day.
- People's data is in `plugin-data/jyotish` inside the agent's Hermes folder. Take a backup from Settings > Backup.
- To update the bot, upload the changed files to GitHub, run the install command from step 3 again with `--force` added, copy `deploy/SOUL.md` into
  the SOUL editor again if it changed, and restart the gateway. Saved people are not touched.
