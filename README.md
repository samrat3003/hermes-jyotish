# Jyotish bot for Hermes Agent

A Vedic astrology assistant on Telegram. It runs as a plugin inside [Hermes Agent](https://github.com/NousResearch/hermes-agent)
on your own cloud server. Python code does every calculation; the language model only interprets the results.

## Install

To use Nous Research's own hosting instead of your own server, follow `deploy/CLOUD.md`.

You need a small Linux server with Docker, and three things:

1. A bot token: message @BotFather in Telegram and send `/newbot`
2. Your numeric Telegram ID: message @userinfobot
3. An OpenRouter API key, and the id of a model that supports tool calling

Copy this folder to the server over SSH, then:

    cd hermes-jyotish/deploy
    ./install.sh

It asks for those values, enables the plugin and starts the bot. No ports are opened.

## Let other people in

Anyone else who messages the bot gets a pairing code. Approve it with:

    docker exec -u hermes hermes-jyotish hermes pairing approve telegram CODE

Each Telegram account sees only the people it saved. To let someone ask about a chart you made, tell the bot
"share Ravi's chart with 123456789", using their Telegram ID.

## Use

| Say | What happens |
|---|---|
| Create a profile for Ravi Kumar, 15 May 1990, 10:30 am, Vijayawada | Saves the birth chart |
| How is Ravi's career this year? | Prediction from chart, dasha and transits |
| Daily brief for Ravi | Today's brief |
| Monthly prediction for Ravi | A month before today to a month after, period by period, cut at his dasha dates |
| Ravi's March 2027 | That calendar month, overall and by dasha dates |
| Send me Ravi's brief every day at 6:30 | Scheduled direct message |
| Match Ravi and Sita | 36 gunas, Rajju, Vedha, Mangal dosha |
| Good time to buy a car in Hyderabad next month for Ravi | Muhurta windows |
| Rahu kalam in Chennai tomorrow | Kalas |

Four commands answer without using the model: `/people`, `/kundli name`, `/month name`, `/kaal name or town`.
`/month name next` or `/month name 2027-03` shows the dates for another month.
`/kundli name D7` shows one divisional chart.

Muhurta activities: marriage, engagement, housewarming, bhumi puja, property, vehicle, business, job, travel, naming,
starting education, mundan, gold, general.

## Where data lives

    deploy/data/plugin-data/jyotish/users/telegram-<id>/
      interactions.jsonl          messages about nobody in particular
      people/ravi-kumar/
        profile.json              birth details and current town
        chart.json, chart.md      birth chart
        interactions.jsonl        every question and answer about this person
        daily/2026-12-24.json     transits used for that day's reading

`./backup.sh` keeps the last 14 archives. Files are readable only by the bot's user but are not encrypted, and anyone
with admin access to the server can read them. Hermes also keeps its own chat transcripts under `deploy/data`, so deleting
a person removes this folder but not those transcripts or old backups. Birth details and questions are sent to the
model provider you choose.

## Calculation choices

- Swiss Ephemeris (Moshier model), Lahiri ayanamsa, whole-sign houses, mean Rahu/Ketu
- Vimshottari dasha with a 365.25-day year
- Sunrise: upper edge of the Sun with refraction. Lunar months end at new moon (amanta)
- Historical time zones and daylight saving are applied; skipped or repeated clock times are questioned
- Divisional charts: D2, D3, D4, D7, D9, D10, D12, D24 and D60, by the Parashari rules, with houses from each chart's own
  lagna. A warning appears when 5 minutes' error in birth time would change that lagna. D60 is never used in predictions
- Jaimini follows K. N. Rao: seven chara karakas, and Chara dasha counted to the sign's lord less one. For Scorpio and
  Aquarius, the co-lord with more planets beside it is used, then the one with the higher degree
- Predictions weigh Parashari 28%, the topic's divisional chart 12%, Jaimini 25%, classical books 15%, Lal Kitab 10% and
  nakshatra 10%.
  Change `WEIGHTS` in `engine/synthesis.py` to suit yourself. The books are listed in `docs/SOURCES.md`. `engine/synthesis.py` tallies each one's supports and
  challenges; this keeps answers consistent and is not a classical strength calculation
- A running mahadasha or antardasha linked to the topic counts in the Parashari and Jaimini scores, one fact each. The
  Vimshottari lord is judged by sign, house and combustion, and the Chara dasha sign by the benefics and malefics in or
  aspecting it. Pratyantardasha is used for timing only
- Around today, the periods are pratyantardashas, and one longer than 30 days is also cut at its sookshma dashas
- Each period carries the results Parashara gives for that pair of lords (`engine/dasha_texts.py`). Its tone adds two votes:
  how strong the lord is in the birth chart, and whether Parashara's result helps or strains. If they differ it is mixed
- A named month is split at pratyantardasha or sookshma dasha changes, whichever gives ten periods or
  fewer. These dates are sensitive: one minute of birth time can move them by days, and the reading says by how many
- Without a birth time, lagna, houses, dashas and ashtakavarga are withheld
- Matching tables differ slightly between schools (Vashya, Yoni, Gana). `engine/matching.py` holds the version used
- Muhurta skips Rahu Kalam, Yamagandam, Gulika, Dur Muhurtam, Varjyam, Bhadra, Rikta tithis, Vyatipata and Vaidhriti.
  Major ceremonies also skip Kharmas, Adhika months and combust Jupiter or Venus; weddings and housewarmings skip
  Chaturmas. It does not check the full muhurta chart, eclipses or family custom

## Develop

    pip install -r requirements-dev.txt
    pytest

    plugin/jyotish/engine/   calculations, storage and service: no Hermes imports
    plugin/jyotish/adapter.py  user identity, logging, commands, schedules
    plugin/jyotish/schemas.py  tool descriptions the model sees
    deploy/SOUL.md             how the bot speaks and interprets
    tests/                     includes published Drik Panchang timings for 24 December 2026

After a change, run `deploy/update.sh` on the server. To upgrade Hermes, set `HERMES_TAG` in `deploy/.env` to a version
you have tried, then `docker compose pull && docker compose up -d`. Daily brief scheduling uses two internal Hermes
functions, so test it after an upgrade.

## Licences

Swiss Ephemeris is AGPL or a paid licence from Astrodienst, so this project is AGPL-3.0-or-later. If you offer the bot to
the public, publish your source to its users or buy the commercial licence. Place data: GeoNames, CC BY 4.0.
