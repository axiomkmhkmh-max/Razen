"""Telegram message handlers. Gameplay uses text messages, never keyboards."""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from razen.data.content_catalog import (
    boss_by_id,
    catalogue_counts,
    dungeon_by_id,
    item_by_id,
    list_catalogue,
)
from razen.data.endgame import EQUIPMENT
from razen.data.world_economy import ITEM_NAMES, REGIONS
from razen.interaction.router import TextRouter
from razen.locales import en, fa
from razen.services.boss_fights import BossFightService
from razen.services.coop_dungeons import CoopDungeonService
from razen.services.coop_raids import CoopRaidService
from razen.services.dungeon_runs import DungeonRunService
from razen.services.gameplay import GameplayService
from razen.services.grimoires import GrimoireService
from razen.services.minigames import MiniGameService
from razen.services.operations import OperationsService
from razen.services.players import PlayerService
from razen.services.world_economy import WorldEconomyService

router = Router()


def locale_for(language_code: str | None, default: str) -> str:
    code = (language_code or default).lower()
    return "fa" if code.startswith("fa") else "en"


def messages(locale: str) -> dict[str, str]:
    return fa.MESSAGES if locale == "fa" else en.MESSAGES


def build_text_router(players: PlayerService, grimoires: GrimoireService,
                      game: GameplayService, world: WorldEconomyService, operations: OperationsService, mini_games: MiniGameService, boss_fights: BossFightService, dungeon_runs: DungeonRunService, coop_raids: CoopRaidService, coop_dungeons: CoopDungeonService) -> TextRouter:
    text_router = TextRouter()

    async def show_help(message: Message, locale: str) -> None:
        await message.answer(messages(locale)["help"])

    async def show_profile(message: Message, locale: str) -> None:
        player = await players.get(message.from_user.id)
        if not player:
            await message.answer(messages(locale)["profile_missing"])
            return
        grimoire = player.get("grimoire")
        await message.answer(messages(locale)["profile"].format(
            name=player["name"], level=player["level"],
            grimoire=grimoire.get("rarity", "unknown") if grimoire else "none",
            affinity=grimoire.get("affinity", "unknown") if grimoire else "none",
            region=messages(locale).get("region_" + player.get("region", "clover"), player.get("region", "clover")),
            style=messages(locale).get("style_" + player.get("combat_style", "tactical"), player.get("combat_style", "tactical")),
            xp=player.get("experience", 0), tokens=player.get("tokens", 0),
        ))

    async def begin(message: Message, locale: str) -> None:
        if await players.get(message.from_user.id):
            await show_profile(message, locale)
            return
        await players.begin_registration(message.from_user.id, locale)
        await message.answer(messages(locale)["registration_intro"])

    async def grimoire_ceremony(message: Message, locale: str) -> None:
        status, award = await grimoires.award_once(message.from_user.id)
        key = {"no_character": "profile_missing", "already_has_grimoire": "grimoire_existing",
               "awarded": "grimoire_awarded", "retry": "grimoire_retry"}[status]
        if status == "awarded" and award:
            await message.answer(messages(locale)[key].format(
                rarity=award["rarity"], affinity=award["affinity"]))
        else:
            await message.answer(messages(locale)[key])

    async def train(message: Message, locale: str) -> None:
        player, gained = await game.train(message.from_user.id)
        if player is None:
            key = "cooldown" if gained == -1 else "profile_missing"
            await message.answer(messages(locale)[key])
            return
        await message.answer(messages(locale)["trained"].format(
            gained=gained, level=player["level"], xp=player["experience"]))

    async def spellbook(message: Message, locale: str) -> None:
        player, spells = await game.spellbook(message.from_user.id)
        if player is None:
            await message.answer(messages(locale)["profile_missing"])
            return
        if not spells:
            await message.answer(messages(locale)["spellbook_empty"])
            return
        lines = [messages(locale)["spellbook_title"]]
        for key, spell in spells:
            lines.append(f"• {spell['fa'] if locale == 'fa' else spell['en']} — {key} | MP {spell['mana']}")
        await message.answer("\n".join(lines))

    async def start_battle(message: Message, locale: str) -> None:
        started, battle = await game.start_battle(message.from_user.id)
        if battle is None:
            await message.answer(messages(locale)["profile_missing"])
        elif started:
            await message.answer(messages(locale)["battle_started"].format(
                enemy=battle["enemy_name"], hp=battle["player_hp"], enemy_hp=battle["enemy_hp"]))
        else:
            await message.answer(messages(locale)["battle_exists"].format(hp=battle["enemy_hp"]))

    async def battle_action(message: Message, locale: str, action: str,
                            spell_key: str | None = None) -> None:
        status, battle = await game.battle_action(message.from_user.id, action, spell_key)
        if status == "no_battle":
            await message.answer(messages(locale)["no_battle"])
        elif status == "unknown_spell":
            await message.answer(messages(locale)["unknown_spell"])
        elif status == "battle_conflict":
            await message.answer(messages(locale)["battle_conflict"])
        else:
            await message.answer(messages(locale)[f"battle_{status}"].format(
                hp=battle["player_hp"], enemy_hp=battle["enemy_hp"], mana=battle["player_mana"]))

    async def explore(message: Message, locale: str, region: str) -> None:
        key, result = await game.explore(message.from_user.id, region)
        if result["player"] is None:
            await message.answer(messages(locale)["profile_missing"])
            return
        title = REGIONS[key]["fa" if locale == "fa" else "en"]
        await message.answer(messages(locale)["explored"].format(
            region=title, total=result["world"].get("explorations", 0),
            level=result["player"]["level"]))

    async def squad_status(message: Message, locale: str) -> None:
        squad = await game.squad(message.from_user.id)
        if not squad:
            await message.answer(messages(locale)["no_squad"])
            return
        await message.answer(messages(locale)["squad_info"].format(
            name=squad["name"], members=len(squad["members"]),
            reputation=squad.get("reputation", 0)))

    async def inventory(message: Message, locale: str) -> None:
        player, items = await world.inventory(message.from_user.id)
        if player is None:
            await message.answer(messages(locale)["profile_missing"])
            return
        lines = [messages(locale)["inventory_title"].format(gold=player.get("gold", 100), tokens=player.get("tokens", 0))]
        for key, quantity in sorted(items.items()):
            if quantity <= 0:
                continue
            if key in ITEM_NAMES:
                lines.append(f"• {ITEM_NAMES[key][0 if locale == 'fa' else 1]} × {quantity}")
            elif item_by_id(key):
                generated = item_by_id(key)
                lines.append(f"• {generated['name_fa' if locale == 'fa' else 'name_en']} [{generated['rank']}/{generated['slot']}] × {quantity}")
        await message.answer("\n".join(lines))

    async def gather(message: Message, locale: str, region: str) -> None:
        status, amount, player = await world.gather(message.from_user.id, region)
        if status == "no_character":
            await message.answer(messages(locale)["profile_missing"])
            return
        if status == "cooldown":
            await message.answer(messages(locale)["cooldown"])
            return
        data = REGIONS[region]
        resource = ITEM_NAMES[data["resource"]][0 if locale == "fa" else 1]
        await message.answer(messages(locale)["gathered"].format(
            region=data["fa" if locale == "fa" else "en"],
            resource=resource, amount=amount, level=player["level"]))

    async def dungeon(message: Message, locale: str, key: str) -> None:
        status, result = await world.enter_dungeon(message.from_user.id, key)
        if status == "no_character":
            await message.answer(messages(locale)["profile_missing"])
        elif status == "dungeon_cleared":
            data = result["dungeon"]
            await message.answer(messages(locale)["dungeon_cleared"].format(
                dungeon=data["fa" if locale == "fa" else "en"],
                xp=data["xp"], gold=data["gold"]))
        else:
            await message.answer(messages(locale)[status])

    async def craft(message: Message, locale: str, key: str) -> None:
        status, recipe = await world.craft(message.from_user.id, key)
        if status == "crafted":
            await message.answer(messages(locale)["crafted"].format(
                item=recipe["fa" if locale == "fa" else "en"]))
        else:
            await message.answer(messages(locale)[status])

    async def market(message: Message, locale: str) -> None:
        listings = await world.listings()
        if not listings:
            await message.answer(messages(locale)["market_empty"])
            return
        lines = [messages(locale)["market_title"]]
        for listing in listings:
            item = ITEM_NAMES.get(listing["item"], (listing["item"], listing["item"]))
            lines.append(f"#{listing['_id']} — {item[0 if locale == 'fa' else 1]} × {listing['quantity']} — {listing['price']} gold")
        await message.answer("\n".join(lines))


    async def boss_status(message: Message, locale: str) -> None:
        status, boss = await operations.boss_status()
        if status != "ok" or boss is None:
            await message.answer(messages(locale)["boss_missing"])
            return
        await message.answer(messages(locale)["boss_status"].format(
            hp=max(0, boss["hp"]), maximum=boss["max_hp"], status=boss["status"]))

    async def boss_attack(message: Message, locale: str) -> None:
        status, boss, damage = await operations.boss_attack(message.from_user.id)
        if status == "boss_hit" and boss:
            await message.answer(messages(locale)["boss_hit"].format(
                damage=damage, hp=max(0, boss["hp"]), maximum=boss["max_hp"]))
        else:
            await message.answer(messages(locale)[status])

    async def leaderboard(message: Message, locale: str) -> None:
        ranked = await operations.leaderboard()
        if not ranked:
            await message.answer(messages(locale)["leaderboard_empty"])
            return
        lines = [messages(locale)["leaderboard_title"]]
        for index, player in enumerate(ranked, 1):
            lines.append(f"{index}. {player.get('name', 'Mage')} — Lv.{player.get('level', 1)}")
        await message.answer("\n".join(lines))

    async def event_status(message: Message, locale: str) -> None:
        event = await operations.active_event()
        if not event:
            await message.answer(messages(locale)["event_none"])
            return
        data = event.get("data", {})
        await message.answer(messages(locale)["event_active"].format(
            event=data.get("fa" if locale == "fa" else "en", event["event_id"])))

    async def forge_item(message: Message, locale: str, item_key: str) -> None:
        status = await operations.forge(message.from_user.id, item_key)
        await message.answer(messages(locale)[status])

    async def equip_item(message: Message, locale: str, item_key: str) -> None:
        status = await operations.equip(message.from_user.id, item_key)
        await message.answer(messages(locale)[status])

    async def squad_leaderboard(message: Message, locale: str) -> None:
        squads = await operations.squad_leaderboard()
        if not squads:
            await message.answer(messages(locale)["squad_rank_empty"])
            return
        lines = [messages(locale)["squad_rank_title"]]
        for index, squad in enumerate(squads, 1):
            lines.append(f"{index}. {squad['name']} — {squad.get('reputation', 0)} RP")
        await message.answer("\n".join(lines))

    async def admin_status(message: Message, locale: str) -> None:
        allowed, status = await operations.admin_world_status(message.from_user.id)
        if not allowed or status is None:
            await message.answer(messages(locale)["admin_denied"])
            return
        metrics = status["metrics"]
        await message.answer(messages(locale)["admin_status"].format(
            players=metrics["players"], bosses=metrics["active_bosses"],
            events=metrics["active_events"], audits=metrics["audit_records"]))




    async def create_coop_dungeon(message: Message, locale: str, dungeon_id: str) -> None:
        status, run = await coop_dungeons.create(message.from_user.id, dungeon_id.strip())
        if status == "created":
            await message.answer(messages(locale)["coop_dungeon_created"].format(
                run_id=str(run["_id"]), dungeon=dungeon_id.strip(),
                stages=run["stages"], energy=run["dungeon"]["energy_cost"]))
        else:
            await message.answer(messages(locale).get(status, messages(locale)["coop_dungeon_failed"]))

    async def join_coop_dungeon(message: Message, locale: str, payload: str) -> None:
        parts = payload.split()
        if len(parts) != 2:
            await message.answer(messages(locale)["coop_dungeon_join_format"])
            return
        status, run = await coop_dungeons.join(parts[0], message.from_user.id, parts[1].casefold())
        if status == "joined" and run:
            await message.answer(messages(locale)["coop_dungeon_joined"].format(
                run_id=str(run["_id"]), members=len(run["members"])))
        else:
            await message.answer(messages(locale)["coop_dungeon_failed"])

    async def coop_dungeon_action(message: Message, locale: str, payload: str) -> None:
        parts = payload.split()
        if len(parts) != 2:
            await message.answer(messages(locale)["coop_dungeon_action_format"])
            return
        status, run = await coop_dungeons.act(parts[0], message.from_user.id, parts[1].casefold())
        if status in {"action_saved", "round_resolved"} and run:
            if run["status"] == "cleared":
                await message.answer(messages(locale)["coop_dungeon_cleared"].format(
                    xp=run["dungeon"]["reward_xp"], gold=run["dungeon"]["reward_gold"],
                    material=run["dungeon"]["reward_material"]))
            elif run["status"] == "lost":
                await message.answer(messages(locale)["coop_dungeon_lost"])
            else:
                await message.answer(messages(locale)["coop_dungeon_progress"].format(
                    stage=run["stage"], stages=run["stages"], stage_hp=run["stage_hp"],
                    boss_hp=run["boss_hp"], party_hp=run["party_hp"],
                    phase="boss" if run["boss_phase"] else "wave"))
        else:
            await message.answer(messages(locale)["coop_dungeon_failed"])

    async def coop_dungeon_status(message: Message, locale: str, run_id: str) -> None:
        run = await coop_dungeons.status(run_id.strip(), message.from_user.id)
        if run is None:
            await message.answer(messages(locale)["coop_dungeon_failed"])
        elif run["status"] == "cleared":
            await message.answer(messages(locale)["coop_dungeon_cleared"].format(
                xp=run["dungeon"]["reward_xp"], gold=run["dungeon"]["reward_gold"],
                material=run["dungeon"]["reward_material"]))
        elif run["status"] == "lost":
            await message.answer(messages(locale)["coop_dungeon_lost"])
        else:
            await message.answer(messages(locale)["coop_dungeon_progress"].format(
                stage=run["stage"], stages=run["stages"], stage_hp=run["stage_hp"],
                boss_hp=run["boss_hp"], party_hp=run["party_hp"],
                phase="boss" if run["boss_phase"] else "wave"))

    async def create_raid(message: Message, locale: str, boss_id: str) -> None:
        status, raid = await coop_raids.create(message.from_user.id, boss_id.strip())
        if status == "created":
            await message.answer(messages(locale)["raid_created"].format(
                raid_id=str(raid["_id"]), boss=boss_id.strip()))
        else:
            await message.answer(messages(locale)["raid_create_failed"])

    async def join_raid(message: Message, locale: str, payload: str) -> None:
        parts = payload.split()
        if len(parts) != 2:
            await message.answer(messages(locale)["raid_join_format"])
            return
        status, raid = await coop_raids.join(parts[0], message.from_user.id, parts[1].casefold())
        if status == "joined" and raid:
            await message.answer(messages(locale)["raid_joined"].format(
                raid_id=str(raid["_id"]), members=len(raid["members"])))
        else:
            await message.answer(messages(locale)["raid_join_failed"])

    async def raid_action(message: Message, locale: str, payload: str) -> None:
        parts = payload.split()
        if len(parts) != 2:
            await message.answer(messages(locale)["raid_action_format"])
            return
        status, raid = await coop_raids.act(parts[0], message.from_user.id, parts[1].casefold())
        if status in {"action_saved", "round_resolved"} and raid:
            if raid["status"] == "cleared":
                await message.answer(messages(locale)["raid_cleared"].format(
                    xp=raid["boss"].get("reward_xp", 0),
                    gold=raid["boss"].get("reward_gold", 0),
                    drop=raid["boss"].get("drop_item", "—")))
            else:
                await message.answer(messages(locale)["raid_action_result"].format(
                    round=raid["round"], boss_hp=raid["boss_hp"],
                    party_hp=raid["party_hp"], members=len(raid["members"])))
        else:
            await message.answer(messages(locale)["raid_action_failed"])

    async def raid_status(message: Message, locale: str, raid_id: str) -> None:
        raid = await coop_raids.status(raid_id.strip(), message.from_user.id)
        if raid is None:
            await message.answer(messages(locale)["raid_action_failed"])
            return
        if raid["status"] == "cleared":
            await message.answer(messages(locale)["raid_cleared"].format(
                xp=raid["boss"].get("reward_xp", 0),
                gold=raid["boss"].get("reward_gold", 0),
                drop=raid["boss"].get("drop_item", "—")))
            return
        await message.answer(messages(locale)["raid_action_result"].format(
            round=raid["round"], boss_hp=raid["boss_hp"],
            party_hp=raid["party_hp"], members=len(raid["members"])))

    async def choose_dungeon_path(message: Message, locale: str, choice: str) -> None:
        status, run = await dungeon_runs.choose_path(message.from_user.id, choice)
        if status == "branch_chosen" and run:
            await message.answer(messages(locale)["dungeon_branch_chosen"].format(
                node=run.get("branch_node", "—"), modifier=run.get("branch_modifier", "—")))
        else:
            await message.answer(messages(locale)[status])

    async def start_catalogue_dungeon(message: Message, locale: str, dungeon_id: str) -> None:
        status, run = await dungeon_runs.start(message.from_user.id, dungeon_id)
        if status == "started" and run:
            await message.answer(messages(locale)["dungeon_run_started"].format(
                dungeon=dungeon_id, stages=run["dungeon"]["stages"],
                hp=run["player_hp"], energy=run["dungeon"]["energy_cost"]))
        elif status == "run_exists" and run:
            await message.answer(messages(locale)["dungeon_run_exists"].format(
                dungeon=run["dungeon_id"], stage=run["stage"],
                stages=run["dungeon"]["stages"]))
        else:
            await message.answer(messages(locale)[status])

    async def catalogue_dungeon_action(message: Message, locale: str, action: str,
                                       spell_key: str | None = None) -> None:
        status, run = await dungeon_runs.act(message.from_user.id, action, spell_key)
        if run is None:
            await message.answer(messages(locale)[status])
            return
        if status == "cleared":
            key = "dungeon_run_cleared"
        elif status == "lost":
            key = "dungeon_run_lost"
        elif status == "low_mana":
            await message.answer(messages(locale)["low_mana"])
            return
        else:
            key = "dungeon_run_turn"
        await message.answer(messages(locale)[key].format(
            dungeon=run["dungeon_id"], stage=run["stage"],
            stages=run["dungeon"]["stages"], stage_hp=run["stage_hp"],
            boss_hp=run["boss_hp"], hp=run["player_hp"], mana=run["player_mana"],
            xp=run["dungeon"]["reward_xp"], gold=run["dungeon"]["reward_gold"],
            mechanic=run.get("stage_profile", {}).get("mechanic", "—"),
            material=run["dungeon"]["reward_material"]))

    async def show_catalogue_page(message: Message, locale: str, kind: str, page_text: str = "") -> None:
        totals = catalogue_counts()
        total = totals[{"boss": "bosses", "dungeon": "dungeons", "item": "items"}[kind]]
        pages = (total + 9) // 10
        try:
            page = int(page_text) if page_text else 1
        except ValueError:
            page = 0
        if not 1 <= page <= pages:
            await message.answer(messages(locale)["catalogue_page_invalid"].format(pages=pages))
            return
        entries = list_catalogue(kind, (page - 1) * 10, 10)
        lines = [messages(locale)["catalogue_list_header"].format(
            kind=messages(locale)[f"catalogue_kind_{kind}"], page=page, pages=pages,
            total=total)]
        for entry in entries:
            if kind == "boss":
                lines.append(messages(locale)["catalogue_list_boss"].format(
                    id=entry["id"], name=entry["name_fa" if locale == "fa" else "name_en"],
                    level=entry["level"], hp=entry["hp"], attack=entry["attack"]))
            elif kind == "dungeon":
                lines.append(messages(locale)["catalogue_list_dungeon"].format(
                    id=entry["id"], name=entry["name_fa" if locale == "fa" else "name_en"],
                    level=entry["min_level"], stages=entry["stages"], kind=entry["type"]))
            else:
                lines.append(messages(locale)["catalogue_list_item"].format(
                    id=entry["id"], name=entry["name_fa" if locale == "fa" else "name_en"],
                    rank=entry["rank"], slot=entry["slot"],
                    family=entry["family"], effect=entry["effect"]))
        await message.answer("\n".join(lines))

    async def show_equipment(message: Message, locale: str) -> None:
        player = await players.get(message.from_user.id)
        if player is None:
            await message.answer(messages(locale)["profile_missing"])
            return
        equipped = player.get("equipment", {})
        lines = [messages(locale)["equipment_title"]]
        for slot, item_key in sorted(equipped.items()):
            item = EQUIPMENT.get(item_key) or item_by_id(str(item_key))
            if item:
                name = item.get("name_fa" if locale == "fa" else "name_en", item_key)
                lines.append(f"• {slot}: {name}")
        if len(lines) == 1:
            lines.append(messages(locale)["equipment_empty"])
        await message.answer("\n".join(lines))

    async def dungeon_status(message: Message, locale: str) -> None:
        run = await dungeon_runs.status(message.from_user.id)
        if run is None:
            await message.answer(messages(locale)["no_run"])
            return
        await message.answer(messages(locale)["dungeon_run_turn"].format(
            dungeon=run["dungeon_id"], stage=run["stage"],
            stages=run["dungeon"]["stages"], stage_hp=run["stage_hp"],
            boss_hp=run["boss_hp"], hp=run["player_hp"], mana=run["player_mana"],
            mechanic=run.get("stage_profile", {}).get("mechanic", "—")))

    async def boss_fight_status(message: Message, locale: str) -> None:
        fight = await boss_fights.status(message.from_user.id)
        if fight is None:
            await message.answer(messages(locale)["no_fight"])
            return
        await message.answer(messages(locale)["boss_fight_turn"].format(
            boss_hp=fight["boss_hp"], player_hp=fight["player_hp"],
            mana=fight["player_mana"], skill=fight.get("last_boss_skill", "—"),
            drop=fight["boss"]["drop_item"]))

    async def start_catalogue_boss(message: Message, locale: str, boss_id: str) -> None:
        status, fight = await boss_fights.start(message.from_user.id, boss_id)
        if status == "started" and fight:
            await message.answer(messages(locale)["boss_fight_started"].format(
                boss=boss_id, hp=fight["boss_hp"], player_hp=fight["player_hp"]))
        elif status == "fight_exists" and fight:
            await message.answer(messages(locale)["boss_fight_exists"].format(
                boss=fight["boss_id"], hp=fight["boss_hp"]))
        else:
            await message.answer(messages(locale)[status])

    async def catalogue_boss_action(message: Message, locale: str, action: str,
                                    spell_key: str | None = None) -> None:
        status, fight = await boss_fights.act(message.from_user.id, action, spell_key)
        if fight is None:
            await message.answer(messages(locale)[status])
            return
        if status in {"defeated", "lost"}:
            key = "boss_fight_victory" if status == "defeated" else "boss_fight_lost"
        elif status == "low_mana":
            await message.answer(messages(locale)["low_mana"])
            return
        else:
            key = "boss_fight_turn"
        await message.answer(messages(locale)[key].format(
            boss_hp=fight["boss_hp"], player_hp=fight["player_hp"],
            mana=fight["player_mana"], skill=fight.get("last_boss_skill", "—"),
            drop=fight["boss"]["drop_item"]))

    async def daily_minigame(message: Message, locale: str) -> None:
        status, session = await mini_games.start_daily(message.from_user.id)
        if session is None:
            await message.answer(messages(locale)["profile_missing"])
        elif status == "already_completed":
            await message.answer(messages(locale)["minigame_completed"])
        else:
            await message.answer(messages(locale)["minigame_prompt"].format(
                prompt=session["prompt"]))

    async def minigame_answer(message: Message, locale: str, answer: str) -> None:
        status, session = await mini_games.submit_daily(message.from_user.id, answer)
        key = {
            "no_game": "minigame_no_game",
            "wrong_answer": "minigame_wrong",
            "already_completed": "minigame_completed",
            "completed": "minigame_reward",
        }[status]
        if status == "completed" and session:
            await message.answer(messages(locale)[key].format(
                xp=session.get("reward_xp", 35), gold=session.get("reward_gold", 25)))
        else:
            await message.answer(messages(locale)[key])

    async def inspect_boss(message: Message, locale: str, boss_id: str) -> None:
        boss = boss_by_id(boss_id)
        if boss is None:
            await message.answer(messages(locale)["catalogue_missing"])
            return
        lines = [
            messages(locale)["catalogue_boss"].format(
                name=boss["name_fa" if locale == "fa" else "name_en"],
                level=boss["level"], hp=boss["hp"], attack=boss["attack"],
                defense=boss["defense"], style=boss["ai_style"]),
        ]
        for skill in boss["skills"]:
            lines.append(f"• {skill['name']} — {skill['kind']} | {skill['power']} DMG/Power | CD {skill['cooldown']}")
        await message.answer("\n".join(lines))

    async def inspect_dungeon(message: Message, locale: str, dungeon_id: str) -> None:
        dungeon_data = dungeon_by_id(dungeon_id)
        if dungeon_data is None:
            await message.answer(messages(locale)["catalogue_missing"])
            return
        await message.answer(messages(locale)["catalogue_dungeon"].format(
            name=dungeon_data["name_fa" if locale == "fa" else "name_en"],
            level=dungeon_data["min_level"], stages=dungeon_data["stages"],
            kind=dungeon_data["type"], hazard=dungeon_data["hazard_damage"],
            xp=dungeon_data["reward_xp"], gold=dungeon_data["reward_gold"],
            boss=dungeon_data["boss_id"],
            mechanics=", ".join(dungeon_data["mechanics"])))

    async def inspect_item(message: Message, locale: str, item_id: str) -> None:
        item = item_by_id(item_id)
        if item is None:
            await message.answer(messages(locale)["catalogue_missing"])
            return
        stat, value = next(iter(item["stats"].items()))
        await message.answer(messages(locale)["catalogue_item"].format(
            item=item["name_fa" if locale == "fa" else "name_en"], rank=item["rank"], slot=item["slot"],
            family=item["family"], stat=stat, value=value,
            effect=item["effect"], power=item["effect_power"],
            material=item["material"], cost=", ".join(
                f"{key} × {amount}" for key, amount in item["craft_cost"].items()),
            sell=item["sell_value"]))

    text_router.register("help", {"راهنما", "help"}, show_help)
    text_router.register("profile", {"دنیای من", "پروفایل من", "شخصیت من", "my world", "my profile"}, show_profile)
    text_router.register("begin", {"شروع ماجراجویی", "شروع بازی", "begin adventure", "start adventure"}, begin)
    text_router.register("grimoire_ceremony", {"مراسم گریمور", "دریافت گریمور", "گریمور من", "grimoire ceremony", "my grimoire"}, grimoire_ceremony)
    text_router.register("train", {"تمرین جادو", "تمرین", "train magic"}, train)
    text_router.register("spellbook", {"دفتر جادو", "جادوهای من", "spellbook"}, spellbook)
    text_router.register("battle_start", {"شروع نبرد", "مبارزه", "start battle"}, start_battle)
    text_router.register("battle_strike", {"ضربه", "حمله", "strike"}, lambda m, l: battle_action(m, l, "strike"))
    text_router.register("battle_guard", {"دفاع", "دفاع کن", "guard"}, lambda m, l: battle_action(m, l, "guard"))
    text_router.register("battle_dodge", {"جا خالی", "گریز", "dodge"}, lambda m, l: battle_action(m, l, "dodge"))
    text_router.register("explore", {"اکتشاف", "گشت‌وگذار", "explore"}, lambda m, l: explore(m, l, "central"))
    text_router.register("forest", {"جنگل زمرد", "emerald forest"}, lambda m, l: explore(m, l, "forest"))
    text_router.register("ruins", {"ویرانه‌های باستانی", "ancient ruins"}, lambda m, l: explore(m, l, "ruins"))
    text_router.register("squad", {"جوخه من", "گروه من", "my squad"}, squad_status)
    text_router.register("inventory", {"کیف من", "موجودی من", "inventory"}, inventory)
    text_router.register("gather_central", {"جمع‌آوری قلمرو مرکزی", "gather central"}, lambda m, l: gather(m, l, "central"))
    text_router.register("gather_forest", {"جمع‌آوری جنگل زمرد", "gather forest"}, lambda m, l: gather(m, l, "forest"))
    text_router.register("gather_ruins", {"جمع‌آوری ویرانه‌ها", "gather ruins"}, lambda m, l: gather(m, l, "ruins"))
    text_router.register("dungeon_forest", {"سیاه‌چال جنگل", "emerald trial"}, lambda m, l: dungeon(m, l, "emerald_trial"))
    text_router.register("dungeon_vault", {"خزانه باستانی", "ancient vault"}, lambda m, l: dungeon(m, l, "ancient_vault"))
    text_router.register("market", {"بازار", "market"}, market)
    text_router.register("equipment_status", {"تجهیزات من", "my equipment"}, show_equipment)
    text_router.register("dungeon_status", {"وضعیت دانجن", "dungeon status"}, dungeon_status)
    text_router.register("boss_fight_status", {"وضعیت نبرد باس", "boss fight status"}, boss_fight_status)
    text_router.register("boss_status", {"وضعیت باس جهانی", "world boss"}, boss_status)
    text_router.register("boss_attack", {"حمله به باس جهانی", "attack world boss"}, boss_attack)
    text_router.register("leaderboard", {"رتبه‌بندی", "leaderboard"}, leaderboard)
    text_router.register("squad_leaderboard", {"رتبه‌بندی جوخه‌ها", "squad leaderboard"}, squad_leaderboard)
    text_router.register("admin_status", {"وضعیت مدیریت", "admin status"}, admin_status)
    text_router.register("event_status", {"رویداد جهانی", "world event"}, event_status)
    text_router.register("daily_minigame", {"مینی‌گیم روزانه", "daily mini game"}, daily_minigame)
    text_router.register("dungeon_strike", {"ضربه در دانجن", "dungeon strike"},
                         lambda m, l: catalogue_dungeon_action(m, l, "strike"))
    text_router.register("dungeon_guard", {"دفاع در دانجن", "dungeon guard"},
                         lambda m, l: catalogue_dungeon_action(m, l, "guard"))
    text_router.register("dungeon_dodge", {"جا خالی در دانجن", "dungeon dodge"},
                         lambda m, l: catalogue_dungeon_action(m, l, "dodge"))
    text_router.register("boss_strike", {"ضربه به باس", "boss strike"},
                         lambda m, l: catalogue_boss_action(m, l, "strike"))
    text_router.register("boss_guard", {"دفاع در برابر باس", "boss guard"},
                         lambda m, l: catalogue_boss_action(m, l, "guard"))
    text_router.register("boss_dodge", {"جا خالی از باس", "boss dodge"},
                         lambda m, l: catalogue_boss_action(m, l, "dodge"))
    text_router.register_prefix("dungeon_start", {"شروع دانجن", "start dungeon"}, start_catalogue_dungeon)
    text_router.register_prefix("coop_dungeon_create", {"ساخت دانجن گروهی", "create coop dungeon"}, create_coop_dungeon)
    text_router.register_prefix("coop_dungeon_join", {"عضویت دانجن گروهی", "join coop dungeon"}, join_coop_dungeon)
    text_router.register_prefix("coop_dungeon_action", {"حرکت دانجن گروهی", "coop dungeon action"}, coop_dungeon_action)
    text_router.register_prefix("coop_dungeon_status", {"وضعیت دانجن گروهی", "coop dungeon status"}, coop_dungeon_status)
    text_router.register_prefix("raid_create", {"ساخت رید", "create raid"}, create_raid)
    text_router.register_prefix("raid_join", {"عضویت رید", "join raid"}, join_raid)
    text_router.register_prefix("raid_action", {"حرکت رید", "raid action"}, raid_action)
    text_router.register_prefix("raid_status", {"وضعیت رید", "raid status"}, raid_status)
    text_router.register_prefix("dungeon_path", {"انتخاب مسیر", "choose path"}, choose_dungeon_path)
    text_router.register_prefix("dungeon_spell", {"جادو در دانجن", "dungeon cast"},
                                lambda m, l, key: catalogue_dungeon_action(m, l, "spell", key.replace(" ", "_")))
    text_router.register_prefix("boss_start", {"شروع نبرد باس", "start boss fight"}, start_catalogue_boss)
    text_router.register_prefix("boss_spell", {"جادو روی باس", "boss cast"},
                                lambda m, l, key: catalogue_boss_action(m, l, "spell", key.replace(" ", "_")))
    text_router.register_prefix("minigame_answer", {"پاسخ مینی‌گیم", "mini game answer"}, minigame_answer)
    text_router.register("list_bosses_first", {"فهرست باس‌ها", "list bosses"},
                         lambda m, l: show_catalogue_page(m, l, "boss"))
    text_router.register("list_dungeons_first", {"فهرست دانجن‌ها", "list dungeons"},
                         lambda m, l: show_catalogue_page(m, l, "dungeon"))
    text_router.register("list_items_first", {"فهرست آیتم‌ها", "list items"},
                         lambda m, l: show_catalogue_page(m, l, "item"))
    text_router.register_prefix("list_bosses", {"فهرست باس‌ها", "list bosses"},
                                lambda m, l, page: show_catalogue_page(m, l, "boss", page))
    text_router.register_prefix("list_dungeons", {"فهرست دانجن‌ها", "list dungeons"},
                                lambda m, l, page: show_catalogue_page(m, l, "dungeon", page))
    text_router.register_prefix("list_items", {"فهرست آیتم‌ها", "list items"},
                                lambda m, l, page: show_catalogue_page(m, l, "item", page))
    text_router.register_prefix("inspect_boss", {"مشخصات باس", "inspect boss"}, inspect_boss)
    text_router.register_prefix("inspect_dungeon", {"مشخصات سیاه‌چال", "inspect dungeon"}, inspect_dungeon)
    text_router.register_prefix("inspect_item", {"مشخصات آیتم", "inspect item"}, inspect_item)

    text_router.register("craft_help", {"دستورهای ساخت", "crafting"}, lambda m, l: m.answer(messages(l)["craft_help"]))
    return text_router


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    locale = locale_for(message.from_user.language_code, "fa")
    await message.answer(messages(locale)["welcome"])


def register_text_handlers(dispatcher, players: PlayerService, grimoires: GrimoireService,
                           game: GameplayService, world: WorldEconomyService, operations: OperationsService, mini_games: MiniGameService, boss_fights: BossFightService, dungeon_runs: DungeonRunService, coop_raids: CoopRaidService, coop_dungeons: CoopDungeonService) -> None:
    text_router = build_text_router(players, grimoires, game, world, operations, mini_games, boss_fights, dungeon_runs, coop_raids, coop_dungeons)

    @router.message()
    async def text_handler(message: Message) -> None:
        if not message.text or message.text.startswith("/"):
            return
        locale = locale_for(message.from_user.language_code, "fa")
        if await operations.maintenance_enabled() and not operations.is_admin(message.from_user.id):
            await message.answer(messages(locale)["maintenance_active"])
            return
        if await operations.player_is_banned(message.from_user.id):
            await message.answer(messages(locale)["player_banned"])
            return
        if await players.registration_pending(message.from_user.id):
            status, data = await players.submit_registration(message.from_user.id, message.text, locale)
            prompts = {
                "step": {
                    "awaiting_region": "registration_region",
                    "awaiting_style": "registration_style",
                    "awaiting_name": "registration_name",
                    "awaiting_confirm": "registration_preview",
                },
            }
            if status == "step":
                key = prompts["step"].get(data.get("step"), "registration_intro")
                values = {
                    "name": data.get("name", ""),
                    "region": messages(locale).get("region_" + str(data.get("region")), data.get("region", "")),
                    "style": messages(locale).get("style_" + str(data.get("combat_style")), data.get("combat_style", "")),
                }
                await message.answer(messages(locale)[key].format(**values))
            elif status == "created":
                await message.answer(messages(locale)["registration_complete"].format(
                    name=data["name"],
                    region=messages(locale).get("region_" + data["region"], data["region"]),
                    style=messages(locale).get("style_" + data["combat_style"], data["combat_style"]),
                ))
            else:
                key = {
                    "cancelled": "registration_cancelled",
                    "invalid_region": "registration_region_invalid",
                    "invalid_style": "registration_style_invalid",
                    "invalid_name": "name_invalid",
                    "taken": "name_taken",
                    "confirm_required": "registration_confirm_required",
                    "missing": "registration_missing",
                }.get(status, "registration_missing")
                await message.answer(messages(locale)[key])
            return

        phrase = message.text.strip()

        admin_panel_phrases = {"پنل مدیریت", "مرکز مدیریت", "admin panel", "admin center"}
        if phrase.casefold() in admin_panel_phrases:
            status, panel = await operations.admin_panel(message.from_user.id)
            if status != "ok":
                await message.answer(messages(locale)["admin_denied"])
            else:
                await message.answer(messages(locale)["admin_panel"].format(
                    role=panel["role"], players=panel["players"],
                    bosses=panel["active_bosses"], events=panel["active_events"],
                    audits=panel["audit_records"], owner=panel["owner_id"]))
            return

        token_prefix = "دادن توکن " if locale == "fa" else "grant tokens "
        if phrase.casefold().startswith(token_prefix.casefold()):
            parts = phrase[len(token_prefix):].split()
            if len(parts) != 2 or not all(part.isdigit() for part in parts):
                await message.answer(messages(locale)["admin_token_format"])
            else:
                result = await operations.admin_grant_tokens(
                    message.from_user.id, int(parts[0]), int(parts[1]))
                await message.answer(messages(locale).get(result, result))
            return

        gift_create_prefix = "ساخت کد هدیه " if locale == "fa" else "create gift "
        if phrase.casefold().startswith(gift_create_prefix.casefold()):
            parts = phrase[len(gift_create_prefix):].split()
            if len(parts) not in {4, 5}:
                await message.answer(messages(locale)["admin_gift_format"])
            else:
                try:
                    code, tokens, gold, uses = parts[:4]
                    hours = int(parts[4]) if len(parts) == 5 else 0
                    result = await operations.admin_create_gift_code(
                        message.from_user.id, code, int(tokens), int(gold), int(uses), hours)
                except ValueError:
                    result = "admin_invalid_amount"
                response = messages(locale).get(result, result)
                if result == "gift_code_created":
                    response += f"\n{code.upper()} | TOKENS {tokens} | GOLD {gold} | USES {uses}"
                await message.answer(response)
            return

        redeem_prefix = "دریافت کد " if locale == "fa" else "redeem "
        if phrase.casefold().startswith(redeem_prefix.casefold()):
            result = await operations.redeem_gift_code(
                message.from_user.id, phrase[len(redeem_prefix):].strip())
            await message.answer(messages(locale).get(result, result))
            return

        item_search_prefix = "جستجوی آیتم " if locale == "fa" else "search item "
        if phrase.casefold().startswith(item_search_prefix.casefold()):
            status, found = await operations.admin_search_items(
                message.from_user.id, phrase[len(item_search_prefix):].strip())
            if status != "ok":
                await message.answer(messages(locale).get(status, status))
            elif not found:
                await message.answer(messages(locale)["admin_items_empty"])
            else:
                lines = [messages(locale)["admin_items_title"]]
                for item in found:
                    lines.append(f"{item['id']} | {item['name_fa']} | {item['rank']} | LV {item['level']}")
                await message.answer("\n".join(lines))
            return

        admin_items_phrases = {"فهرست آیتم‌های مدیریت", "admin item list"}
        if phrase.casefold() in admin_items_phrases:
            if not operations.is_admin(message.from_user.id):
                await message.answer(messages(locale)["admin_denied"])
                return
            items = list_catalogue("item", 0, 15)
            lines = [messages(locale)["admin_items_title"]]
            lines.extend(f"{item['id']} | {item['name_fa']} | {item['rank']}" for item in items)
            await message.answer("\n".join(lines))
            return

        grant_item_prefix = "دادن آیتم " if locale == "fa" else "grant item "
        if phrase.casefold().startswith(grant_item_prefix.casefold()):
            parts = phrase[len(grant_item_prefix):].split()
            if len(parts) != 3 or not parts[0].isdigit() or not parts[2].isdigit():
                await message.answer(messages(locale)["admin_item_format"])
            else:
                result = await operations.admin_grant_item(
                    message.from_user.id, int(parts[0]), parts[1], int(parts[2]))
                await message.answer(messages(locale).get(result, result))
            return

        level_prefix = "تنظیم سطح " if locale == "fa" else "set level "
        if phrase.casefold().startswith(level_prefix.casefold()):
            parts = phrase[len(level_prefix):].split()
            if len(parts) != 2 or not all(part.isdigit() for part in parts):
                await message.answer(messages(locale)["admin_invalid_amount"])
            else:
                result = await operations.admin_set_level(
                    message.from_user.id, int(parts[0]), int(parts[1])
                )
                await message.answer(messages(locale)[result])
            return
        broadcast_prefix = "اعلان همگانی " if locale == "fa" else "broadcast "
        if phrase.casefold().startswith(broadcast_prefix.casefold()):
            result = await operations.admin_broadcast(
                message.from_user.id, phrase[len(broadcast_prefix):]
            )
            if result.startswith("broadcast:"):
                _, sent, total = result.split(":")
                await message.answer(messages(locale)["broadcast_result"].format(
                    sent=sent, total=total))
            else:
                await message.answer(messages(locale)[result])
            return
        maintenance_prefix = "مدیریت تعمیرات " if locale == "fa" else "admin maintenance "
        if phrase.casefold().startswith(maintenance_prefix.casefold()):
            value = phrase[len(maintenance_prefix):].strip().casefold()
            if value not in {"on", "off", "روشن", "خاموش"}:
                await message.answer(messages(locale)["maintenance_format"])
            else:
                enabled = value in {"on", "روشن"}
                result = await operations.set_maintenance(message.from_user.id, enabled)
                await message.answer(messages(locale)[result])
            return
        prefix_match = text_router.resolve_prefix(phrase)
        if prefix_match is not None:
            prefix_route, remainder = prefix_match
            await prefix_route.handler(message, locale, remainder)
            return
        if phrase.startswith("جادو ") or phrase.casefold().startswith("cast "):
            raw_spell = phrase[5:].strip()
            spell_key = raw_spell.casefold().replace(" ", "_")
            status, battle = await game.battle_action(message.from_user.id, "spell", spell_key)
            if status == "no_battle":
                await message.answer(messages(locale)["no_battle"])
            elif status == "unknown_spell":
                await message.answer(messages(locale)["unknown_spell"])
            else:
                await message.answer(messages(locale)[f"battle_{status}"].format(
                    hp=battle["player_hp"], enemy_hp=battle["enemy_hp"],
                    mana=battle["player_mana"]))
            return

        forge_prefix = "ساخت تجهیزات " if locale == "fa" else "forge "
        equip_prefix = "تجهیز " if locale == "fa" else "equip "
        event_prefix = "فعال‌سازی رویداد " if locale == "fa" else "start event "
        if phrase.casefold().startswith(forge_prefix.casefold()):
            status = await operations.forge(message.from_user.id, phrase[len(forge_prefix):].strip().casefold())
            await message.answer(messages(locale)[status])
            return
        if phrase.casefold().startswith(equip_prefix.casefold()):
            status = await operations.equip(message.from_user.id, phrase[len(equip_prefix):].strip().casefold())
            await message.answer(messages(locale)[status])
            return
        if phrase.casefold().startswith(event_prefix.casefold()):
            ok = await operations.start_event(message.from_user.id, phrase[len(event_prefix):].strip().casefold())
            await message.answer(messages(locale)["event_started" if ok else "admin_denied"])
            return

        craft_prefix = "ساخت آیتم " if locale == "fa" else "craft "
        if phrase.casefold().startswith(craft_prefix.casefold()):
            status, recipe = await world.craft(
                message.from_user.id, phrase[len(craft_prefix):].strip().casefold()
            )
            if status == "crafted":
                await message.answer(messages(locale)["crafted"].format(
                    item=recipe["fa" if locale == "fa" else "en"]))
            else:
                await message.answer(messages(locale)[status])
            return

        sell_prefix = "فروش " if locale == "fa" else "sell "
        if phrase.casefold().startswith(sell_prefix.casefold()):
            parts = phrase[len(sell_prefix):].split()
            if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
                ok = await world.list_item(message.from_user.id, parts[0], int(parts[1]), int(parts[2]))
                key = "listing_created" if ok else "listing_failed"
            else:
                key = "listing_format"
            await message.answer(messages(locale)[key])
            return

        buy_prefix = "خرید " if locale == "fa" else "buy "
        if phrase.casefold().startswith(buy_prefix.casefold()):
            ok = await world.buy(message.from_user.id, phrase[len(buy_prefix):].strip())
            await message.answer(messages(locale)["purchase_ok" if ok else "purchase_failed"])
            return

        create_prefix = "ساخت جوخه " if locale == "fa" else "create squad "
        join_prefix = "عضویت جوخه " if locale == "fa" else "join squad "
        if phrase.casefold().startswith(create_prefix.casefold()):
            created = await game.create_squad(message.from_user.id, phrase[len(create_prefix):])
            await message.answer(messages(locale)["squad_created" if created else "squad_failed"])
            return
        if phrase.casefold().startswith(join_prefix.casefold()):
            joined = await game.join_squad(message.from_user.id, phrase[len(join_prefix):])
            await message.answer(messages(locale)["squad_joined" if joined else "squad_failed"])
            return

        route = text_router.resolve(phrase)
        if route is None:
            await message.answer(messages(locale)["unknown"])
            return
        await route.handler(message, locale)

    dispatcher.include_router(router)
