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
- Admin operations center with root-owner access, player/world metrics, persistent maintenance switch, player-level controls, audited token/item grants, item-catalogue search, gift-code creation/redemption with use limits and optional expiry, and bounded concurrent broadcasts.
- Deployment-version release announcements: registered players are notified once per deployed version and asked to send `/start` to refresh the bot session.
- Persistent role-based cooperative raids with tank/healer/striker/support contributions, one-action-per-round locking, boss retaliation and party defeat.
- Branching dungeon routes with persisted decisions, route-specific HP/mana and reward modifiers.
- Normalized item power/economy diagnostics and exhaustive metadata validation across the generated catalogue.
- Startup connectivity checks for MongoDB and Telegram before polling; Railway worker and restart configuration.
- Opt-in real MongoDB and Telegram API integration smoke tests (credentials supplied only through environment variables).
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
| ساخت رید boss_0001 | create raid boss_0001 | Create a cooperative raid |
| ساخت دانجن گروهی dungeon_0008 | create coop dungeon dungeon_0008 | Create a co-op dungeon run |
| عضویت دانجن گروهی RUN_ID healer | join coop dungeon RUN_ID healer | Join a co-op dungeon with a role |
| حرکت دانجن گروهی RUN_ID strike | coop dungeon action RUN_ID strike | Submit a co-op dungeon action |
| وضعیت دانجن گروهی RUN_ID | coop dungeon status RUN_ID | View co-op dungeon progress |
| عضویت رید RAID_ID healer | join raid RAID_ID healer | Join a raid with a role |
| حرکت رید RAID_ID strike | raid action RAID_ID strike | Submit a raid-round action |
| انتخاب مسیر left | choose path left | Choose a branching dungeon route |
| مدیریت تعمیرات روشن | admin maintenance on | Pause non-admin gameplay |
| تنظیم سطح ID LEVEL | set level ID LEVEL | Admin player-level adjustment |
| اعلان همگانی TEXT | broadcast TEXT | Admin broadcast to registered players |\n| پنل مدیریت | admin panel | Open the root/admin operations center |\n| فهرست آیتم‌های مدیریت | admin item list | Browse the admin item catalogue |\n| جستجوی آیتم TERM | search item TERM | Search generated items |\n| دادن توکن ID AMOUNT | grant tokens ID AMOUNT | Grant premium game tokens (admin) |\n| دادن آیتم ID ITEM AMOUNT | grant item ID ITEM AMOUNT | Grant a catalogue item/material (admin) |\n| ساخت کد هدیه CODE TOKENS GOLD USES [HOURS] | create gift CODE TOKENS GOLD USES [HOURS] | Create a limited-use gift code |\n| دریافت کد CODE | redeem CODE | Redeem a gift code once per player |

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
2. Set `BOT_TOKEN` and `MONGODB_URI`. The root owner defaults to Telegram ID `8766176697`; set `OWNER_ID` to override it. For additional admins, set `ADMIN_IDS` to a comma-separated allowlist of Telegram numeric user IDs.
3. Install: `python -m pip install -e ".[dev]"`.
4. Run: `python -m razen`.
5. Test: `pytest -q`.
6. Lint: `ruff check .`.

Never commit secrets or production player data.


## Optional audit channel

Set `LOG_CHANNEL_ID` to a Telegram channel or group ID and add the bot with permission to post messages. Admin actions, moderation changes and anti-abuse cooldown events are then mirrored to that channel. Database audit records remain the persistent source of truth.


## Integration and deployment verification

- The process now pings MongoDB and calls Telegram `getMe` before polling. A bad database URI or bot token therefore fails visibly at startup instead of appearing as a silent idle bot.
- Railway uses `railway.json` and a `worker` Procfile process with `python -m razen`; configure `BOT_TOKEN`, `MONGODB_URI`, `MONGODB_DATABASE`, and `ADMIN_IDS` as Railway variables.
- Optional live integration tests:
  - `RAZEN_TEST_MONGODB_URI=<isolated-test-database-uri> pytest -q tests/test_mongo_integration.py`
  - `RAZEN_TEST_BOT_TOKEN=<test-bot-token> pytest -q tests/test_telegram_integration.py`
- To enable the Telegram smoke test in GitHub Actions, add a dedicated test-bot token as the repository Actions secret `RAZEN_TEST_BOT_TOKEN`.
- These live tests are skipped when their dedicated environment variables are absent. They do not use production credentials or modify production data.
- The item balance module reports a normalized power score and recommended sell value; it is a diagnostic baseline, not a substitute for live economy telemetry and player cohort tuning.
\n\n## Release notifications\n\nOn Railway, the bot uses `RAILWAY_GIT_COMMIT_SHA` as its deployment version by default. When a new commit is deployed, registered players receive one notification asking them to send `/start`. The version claim is persisted in MongoDB, so routine process restarts do not repeat the message. Set `APP_VERSION` only when you want to override the automatic Railway commit version.\n\n## Owner tools\n\nThe owner can open `پنل مدیریت` / `admin panel`, browse or search the 20,000-item catalogue, grant tokens and items, and create gift codes. Gift-code syntax: `ساخت کد هدیه CODE TOKENS GOLD USES [HOURS]`; set one reward to zero if only the other is needed. Players redeem with `دریافت کد CODE`. Codes are case-insensitive, limited by total uses, and optionally expire.\n