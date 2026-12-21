# RAZEN

A shared-world, text-first magical MMORPG for Telegram, inspired by magical-knight fantasy adventures.

## Locked product decisions

- **World:** one persistent shared world for all players.
- **Grimoire:** random acquisition with server-controlled rarity tables and anti-abuse protections.
- **Combat:** hybrid; the engine resolves combat while players choose meaningful actions through text.
- **Interface:** word-based chat interaction. Gameplay navigation has no reply keyboards or inline keyboards.
- **Locales:** Persian and English are first-class languages.

## Implemented systems

- Python 3.11+, aiogram 3 and asynchronous PyMongo.
- Persian/English phrase routing, persistent registration sessions and unique player/name indexes.
- One-time random grimoire award with atomic persistence.
- Character progression, experience awards and derived base-stat growth.
- Grimoire-affinity spell catalogue and spellbook.
- Level-scaled enemy encounters, strike/guard/dodge actions, mana costs and persistent burn/stun effects.
- Persistent battle sessions with enemy-specific experience and gold rewards.
- Shared-world exploration counters and region records.
- Region-specific resource gathering and shared regional resource statistics.
- Level-gated dungeon trials with energy costs, experience, gold and material rewards.
- Player inventory, crafting recipes and player-to-player market listings with purchase locking.
- Initial magic-knight squad creation, membership and five-member capacity.
- Shared daily world-boss encounters with contribution tracking and one-time participant rewards.
- Time-limited world events, with activation restricted to configured Telegram admin IDs.
- Equipment forging and equipping, with conditional material consumption.
- Player and squad leaderboards for competitive progression.
- Atomic action cooldown records and append-only audit events for anti-abuse visibility.
- Optional Telegram audit-channel notifications for admin actions, cooldowns and moderation.
- Admin world-status metrics for players, bosses, events and audit volume.
- Automated tests for phrase routing, grimoire rules, progression and combat.
- GitHub Actions CI using Ruff and pytest.

## Current text interactions

| Persian phrase | English phrase | Result |
|---|---|---|
| شروع ماجراجویی | begin adventure | Begin character registration |
| دنیای من | my world | Show character profile |
| مراسم گریمور | grimoire ceremony | Receive the one-time random grimoire |
| تمرین جادو | train magic | Gain experience |
| دفتر جادو | spellbook | View spells unlocked by affinity and level |
| شروع نبرد | start battle | Start a level-scaled encounter |
| ضربه / دفاع / جا خالی | strike / guard / dodge | Choose a combat action |
| جادو fire_bolt | cast fire_bolt | Cast an available spell |
| اکتشاف / جنگل زمرد | explore / emerald forest | Explore the shared world |
| جمع‌آوری جنگل زمرد | gather forest | Collect regional resources |
| سیاه‌چال جنگل | emerald trial | Clear a level-gated dungeon |
| خزانه باستانی | ancient vault | Clear a higher-level dungeon |
| کیف من | inventory | View materials and gold |
| ساخت آیتم mana_potion | craft mana_potion | Craft an item from materials |
| بازار | market | Browse active player listings |
| فروش ITEM تعداد قیمت | sell ITEM QUANTITY PRICE | List owned items |
| خرید LISTING_ID | buy LISTING_ID | Purchase an active listing |
| ساخت جوخه NAME | create squad NAME | Create a squad |
| عضویت جوخه NAME | join squad NAME | Join a squad |
| جوخه من | my squad | View squad details |
| وضعیت باس جهانی / حمله به باس جهانی | world boss / attack world boss | Shared boss status and contribution attack |
| ساخت تجهیزات rookie_staff | forge rookie_staff | Forge gear from materials |
| تجهیز rookie_staff | equip rookie_staff | Equip owned gear |
| رتبه‌بندی / رتبه‌بندی جوخه‌ها | leaderboard / squad leaderboard | Player and squad competition |
| رویداد جهانی | world event | View active timed event |
| فعال‌سازی رویداد mana_surge | start event mana_surge | Admin-only world event activation |
| وضعیت مدیریت | admin status | Admin-only operational metrics |

Spell keys, enemy templates, regions, dungeon rewards and recipes are defined in versioned data modules. A spell can only be cast when its affinity matches the player's grimoire and its level requirement is met.

## Architecture

```text
razen/
  bot/                 Telegram handlers
  data/                versioned static game tables
  domain/              pure game rules and value objects
  interaction/         phrase normalization and routing
  locales/             Persian and English messages
  repositories/        MongoDB persistence
  services/            application services
tests/                 automated tests
.github/workflows/     CI
```

## Local setup

Python 3.11+ and MongoDB are required.

1. Copy `.env.example` to `.env`.
2. Set `BOT_TOKEN` and `MONGODB_URI`. For admin-only actions, set `ADMIN_IDS` to a comma-separated allowlist of Telegram numeric user IDs.
3. Install: `python -m pip install -e ".[dev]"`.
4. Run: `python -m razen`.
5. Test: `pytest -q`.
6. Lint: `ruff check .`.

Never commit secrets or production player data.


## Optional audit channel

Set `LOG_CHANNEL_ID` to a Telegram channel or group ID and add the bot with permission to post messages. Admin actions, moderation changes and anti-abuse cooldown events are then mirrored to that channel. Database audit records remain the persistent source of truth.
