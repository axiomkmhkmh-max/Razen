"""English player-facing strings."""

MESSAGES = {
    "coop_dungeon_created": "Co-op dungeon created: {run_id}\nDungeon: {dungeon}\nStages: {stages} | Energy: {energy}\nJoin with: join coop dungeon {run_id} healer",
    "coop_dungeon_join_format": "Format: join coop dungeon RUN_ID ROLE",
    "coop_dungeon_joined": "Joined co-op dungeon {run_id}. Members: {members}/5",
    "coop_dungeon_action_format": "Format: coop dungeon action RUN_ID strike|guard|heal|mark",
    "coop_dungeon_progress": "Co-op dungeon progress\nStage: {stage}/{stages} | Phase: {phase}\nWave HP: {stage_hp} | Boss HP: {boss_hp}\nParty health: {party_hp}",
    "coop_dungeon_cleared": "Co-op dungeon cleared! Each eligible member receives {xp} XP and {gold} gold. Material: {material}",
    "coop_dungeon_lost": "The party was defeated in the co-op dungeon.",
    "coop_dungeon_failed": "Co-op dungeon action failed; check the ID, role or party state.",

    "raid_created": "Raid created: {raid_id}\nBoss: {boss}\nJoin with: join raid {raid_id} healer",
    "raid_create_failed": "Could not create the raid. Check the boss ID and character.",
    "raid_join_format": "Format: join raid RAID_ID ROLE (tank/healer/striker/support)",
    "raid_joined": "Joined raid {raid_id}. Members: {members}/5",
    "raid_join_failed": "Could not join; raid may be closed/full or role invalid.",
    "raid_action_format": "Format: raid action RAID_ID strike|guard|heal|mark",
    "raid_action_result": "Raid status | Round {round}\nBoss HP: {boss_hp}\nParty health: {party_hp}\nMembers: {members}",
    "raid_cleared": "Raid cleared! Each eligible member receives {xp} XP and {gold} gold. Drop: {drop}",
    "raid_action_failed": "Raid action failed. Check membership, ID and action.",
    "dungeon_branch_chosen": "Path selected. Next node: {node}\nPath effect: {modifier}",
    "branch_unavailable": "This dungeon has no active branching path.",
    "branch_invalid": "That choice is not valid at the current node.",

    "welcome": "Welcome to RAZEN, young mage! ✨\nBeyond this gate lie mysterious kingdoms, grimoires, and adventures waiting to be written.\nWhen you are ready, choose “Begin Adventure” and step into your own magical journey.",
    "registration_name": "✨ Wonderful. Now it is time to choose your mage name.\nPick a name the lands of RAZEN will remember.\n\nYour name must be 2–24 characters. Send it here.",
    "registration_intro": "🍀 THE GRIMOIRE GATE IS OPEN!\n\nBefore entering the realm, choose the kingdom you call home. Each kingdom holds its own secrets and path.\n\nChoose your homeland. Your adventure begins here.",
    "registration_region": "🌍 Your homeland is chosen! Now choose how you will face the battles ahead.",
    "registration_region_invalid": "Unknown kingdom. Choose one of the four listed kingdoms.",
    "registration_style": "⚔️ Choose your combat style:\nAggressive — focus on powerful attacks\nDefensive — greater resilience\nTactical — balanced and flexible magic\n\nEach path shapes a different way to grow.",
    "registration_style_invalid": "Invalid style. Send aggressive, defensive, or tactical.",
    "registration_preview": "📜 MAGE PACT\n\nName: {name}\nHomeland: {region}\nCombat style: {style}\n\nConfirm this identity? Your place in RAZEN will be recorded. You can still go back and make changes.",
    "registration_confirm_required": "Send “confirm” to create your character or “back” to edit.",
    "registration_cancelled": "🌙 You have stepped away from the ceremony for now. No worries—the gate will be here whenever you are ready. Send “begin adventure” to return.",
    "registration_missing": "Registration session not found. Send “begin adventure” to restart.",
    "region_clover": "Clover Kingdom",
    "region_heart": "Heart Kingdom",
    "region_diamond": "Diamond Kingdom",
    "region_spade": "Spade Kingdom",
    "style_aggressive": "Aggressive",
    "style_defensive": "Defensive",
    "style_tactical": "Tactical",

    "registration_complete": "🌟 The pact is sealed, mage {name}!\n\nHomeland: {region}\nCombat style: {style}\n\nWelcome to RAZEN. Your journey has begun. Head to the Grimoire Hall and claim the grimoire meant for you. 📖",
    "profile_missing": "Your magical identity has not been recorded yet. Send “begin adventure” and let’s create your character before you enter the world. ✨",
    "profile": "🌍 My World\nName: {name}\nHomeland: {region}\nCombat style: {style}\nLevel: {level}\nExperience: {xp}\nTokens: {tokens}\nGrimoire: {grimoire}\nAffinity: {affinity}",
    "unknown": "I couldn't recognize that phrase. Send “help” for available phrases.",
    "help": (
        "RAZEN help\n"
        "begin adventure — create a character\n"
        "my world — view your character\n"
        "grimoire ceremony — receive a random grimoire\n"
        "train magic — gain experience\n"
        "spellbook — view unlocked spells\n"
        "start battle — level-scaled encounter\n"
        "strike / guard / dodge / cast fire_bolt — combat actions\n"
        "explore / emerald forest / ancient ruins — travel\n"
        "gather forest — collect regional resources\n"
        "emerald trial / ancient vault — clear a dungeon\n"
        "inventory — view resources and gold\n"
        "craft mana_potion — craft an item\n"
        "market / sell ITEM QUANTITY PRICE / buy LISTING_ID — trade\n"
        "create squad NAME / join squad NAME / my squad — squad system\n"
        "world boss / attack world boss — shared boss encounter\n"
        "forge rookie_staff / equip rookie_staff — equipment\n"
        "leaderboard / squad leaderboard — competition\n"
        "world event — timed events\n"
        "start event mana_surge / admin status — admin only\n"
        "daily mini game — daily challenge and reward\n"
        "mini game answer NUMBER — submit your answer\n"
        "list bosses 2 / list dungeons 2 / list items 2 — browse content pages\n"
        "inspect boss boss_0001 / inspect dungeon dungeon_0001 / inspect item item_0001\n"
        "start boss fight boss_0001 / boss strike / boss guard / boss dodge / boss cast fire_bolt\n"
        "create raid boss_0001 / join raid RAID_ID healer / raid action RAID_ID strike — cooperative raid\n"
        "create coop dungeon dungeon_0008 / join coop dungeon RUN_ID healer / coop dungeon action RUN_ID strike / coop dungeon status RUN_ID\n"
        "choose path left / middle / right — branching dungeon decision\n"
        "admin maintenance on/off / set level ID LEVEL / broadcast TEXT — admin tools\n"
        "help — show this message"
    ),
    "name_invalid": "Your name must be between 2 and 24 characters. Try another name.",
    "name_taken": "That name is currently unavailable. Please choose another.",
    "grimoire_awarded": "📖 Grimoire ceremony complete!\nGrimoire: {rarity}\nMagic affinity: {affinity}",
    "grimoire_existing": "Your grimoire is already registered. You cannot roll again.",
    "grimoire_retry": "The grimoire could not be saved. Please try again.",
    "trained": "Training complete. You gained {gained} experience.\nLevel: {level} | Current XP: {xp}",
    "spellbook_empty": "No spells are unlocked yet. Receive your grimoire first.",
    "spellbook_title": "📖 Your spellbook:",
    "battle_started": "Battle started against {enemy}!\nYour HP: {hp}\nEnemy HP: {enemy_hp}\nChoose strike, guard, dodge or a spell.",
    "battle_exists": "You already have an active battle. Enemy HP: {hp}. Choose your next action.",
    "no_battle": "You have no active battle. Send “start battle”.",
    "unknown_spell": "That spell is not available for your current grimoire or level.",
    "battle_strike": "Strike resolved.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_guard": "Guard stance used.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_dodge": "You dodged the attack.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_spell": "Spell cast.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_low_mana": "You do not have enough mana to cast that spell.",
    "battle_healed": "Healing spell used.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_victory": "Victory! The enemy is defeated and your battle rewards have been granted.",
    "battle_defeat": "You lost this battle. Send “start battle” to try again.",
    "explored": "You travelled to {region}.\nExplorations recorded in the shared world: {total}\nCurrent level: {level}",
    "squad_created": "Squad created. You are its leader.",
    "squad_joined": "You joined the squad.",
    "squad_failed": "Squad creation or joining failed. Check the name or squad capacity.",
    "no_squad": "You are not a member of a squad yet.",
    "squad_info": "Squad: {name}\nMembers: {members}/5\nReputation: {reputation}",
    "inventory_title": "Inventory and wallet | Gold: {gold} | Tokens: {tokens}\nItems and resources:",
    "gathered": "You gathered resources in {region}: {resource} × {amount}\nCurrent level: {level}",
    "dungeon_cleared": "Dungeon {dungeon} cleared!\nXP: +{xp} | Gold: +{gold}",
    "level_low": "Your level is too low to enter this dungeon.",
    "energy_low": "You do not have enough energy to enter this dungeon.",
    "unknown_dungeon": "That dungeon does not exist.",
    "crafted": "Item crafted: {item}",
    "materials_low": "You do not have enough materials to craft this item.",
    "unknown_recipe": "Unknown crafting recipe.",
    "market_empty": "There are no active market listings right now.",
    "market_title": "Active market listings:",
    "listing_created": "Your market listing has been created.",
    "listing_failed": "You do not have enough of that item to list.",
    "listing_format": "Format: sell ITEM_KEY QUANTITY PRICE",
    "craft_help": "Craft with: craft mana_potion or craft reinforced_core",
    "purchase_ok": "Purchase completed.",
    "purchase_failed": "Purchase failed; check the listing or your gold balance.",

    "no_character": "Create your character first.",
    "boss_missing": "The world boss is unavailable.",
    "boss_status": "World boss status\\nHP: {hp} / {maximum}\\nState: {status}",
    "boss_hit": "Attack registered! Damage: {damage}\\nBoss HP: {hp} / {maximum}",
    "boss_defeated": "This boss has already been defeated in this cycle.",
    "cooldown": "This action is cooling down. Try again shortly.",
    "leaderboard_empty": "There are no players to rank yet.",
    "leaderboard_title": "Mage leaderboard",
    "event_none": "There is no active world event.",
    "event_active": "Active world event: {event}",
    "event_started": "World event started.",
    "admin_denied": "This operation is restricted to an authorized admin.",
    "unknown_equipment": "Unknown equipment.",
    "forged": "Equipment forged successfully.",
    "item_missing": "You do not own this item.",
    "equipped": "Equipment equipped successfully.",
    "squad_rank_empty": "There are no squads to rank yet.",
    "squad_rank_title": "Magic Knight squad leaderboard",
    "battle_conflict": "Another action was processed at the same time. Check the current battle state.",
    "minigame_prompt": "RAZEN daily challenge\\nSolve the pattern or equation and send: mini game answer NUMBER\\n{prompt}",
    "minigame_no_game": "Start with “daily mini game” first.",
    "minigame_wrong": "That answer is not correct. Try again.",
    "minigame_completed": "You have already claimed today’s reward.",
    "minigame_reward": "Correct! Daily reward: {xp} XP and {gold} gold.",
    "boss_fight_started": "Boss fight against {boss} started!\\nBoss HP: {hp} | Your HP: {player_hp}",
    "boss_fight_exists": "You already have an active fight against {boss}. Boss HP: {hp}",
    "boss_fight_turn": "Turn resolved.\\nBoss HP: {boss_hp} | Your HP: {player_hp} | Mana: {mana}\\nBoss ability: {skill}",
    "boss_fight_victory": "Victory! The boss is defeated.\\nBoss HP: {boss_hp} | Your HP: {player_hp} | Mana: {mana}\\nItem acquired: {drop}",
    "boss_fight_lost": "You lost the encounter.\\nBoss HP: {boss_hp} | Your HP: {player_hp}",
    "no_fight": "You do not have an active boss fight.",
    "low_mana": "You do not have enough mana.",
    "unknown_boss": "That boss does not exist in the catalogue.",
    "dungeon_run_started": "Entered {dungeon}.\\nStages: {stages} | HP: {hp} | Energy spent: {energy}",
    "dungeon_run_exists": "You are already progressing through {dungeon}, stage {stage}/{stages}.",
    "dungeon_run_turn": "Dungeon progress: {dungeon}\\nStage: {stage}/{stages} | Stage HP: {stage_hp}\\nStage mechanic: {mechanic}\\nFinal boss HP: {boss_hp} | Your HP: {hp} | Mana: {mana}",
    "dungeon_run_cleared": "Dungeon {dungeon} cleared!\\nRewards: {xp} XP, {gold} gold and {material}.",
    "dungeon_run_lost": "You were defeated in {dungeon}. Stage: {stage}/{stages}.",
    "no_run": "You do not have an active dungeon run.",
    "run_exists": "You already have an active dungeon run.",
    "catalogue_kind_boss": "Bosses",
    "catalogue_kind_dungeon": "Dungeons",
    "catalogue_kind_item": "Items",
    "catalogue_page_invalid": "Invalid page. Valid range: 1 to {pages}.",
    "catalogue_list_header": "{kind} catalogue | Page {page}/{pages} | Total: {total}",
    "catalogue_list_boss": "{id} — {name} | Level {level} | HP {hp} | ATK {attack}",
    "catalogue_list_dungeon": "{id} — {name} | Level {level} | Stages {stages} | {kind}",
    "catalogue_list_item": "{id} — {name} | {rank} | {slot} | {family} | Effect: {effect}",
    "catalogue_missing": "No catalogue entry matches that identifier.",
    "catalogue_boss": "Boss: {name}\\nLevel: {level} | HP: {hp} | ATK: {attack} | DEF: {defense}\\nAI style: {style}\\nAbilities:",
    "catalogue_dungeon": "Dungeon: {name}\\nEntry level: {level} | Stages: {stages} | Type: {kind}\\nHazard damage: {hazard}\\nRewards: {xp} XP / {gold} gold\\nFinal boss: {boss}\\nMechanics: {mechanics}",
    "catalogue_item": "Item: {item}\\nRank: {rank} | Slot: {slot} | Family: {family}\\nStat: {stat} +{value}\\nSpecial effect: {effect} ({power})\\nCraft cost: {cost}\\nSell value: {sell} gold.",
    "player_banned": "Access to this account has been suspended.",
    "admin_updated": "Admin operation completed successfully.",
    "admin_invalid_amount": "The supplied identifier or amount is invalid.",
    "equipment_title": "Currently equipped gear:",
    "equipment_empty": "No equipment is currently equipped.",
    "broadcast_result": "Broadcast delivered to {sent} of {total} accounts.",
    "maintenance_active": "The game world is temporarily under maintenance. Please try again later.",
    "maintenance_format": "Format: admin maintenance on or admin maintenance off",
    "admin_status": "RAZEN Admin Center\\nPlayers: {players}\\nActive bosses: {bosses}\\nActive events: {events}\\nAudit records: {audits}",

    "admin_panel": "RAZEN OPERATIONS CENTER | ACCESS: {role}\nRoot owner: {owner}\nPlayers: {players}\nActive bosses: {bosses}\nActive events: {events}\nAudit records: {audits}\n\nCommands:\nadmin item list\nsearch item NAME_OR_ID\ngrant item PLAYER_ID ITEM_ID AMOUNT\ngrant tokens PLAYER_ID AMOUNT\ncreate gift CODE TOKENS GOLD USES [HOURS]\nredeem CODE (players)\nset level PLAYER_ID LEVEL\nbroadcast TEXT\nadmin maintenance on/off",
    "admin_token_format": "Format: grant tokens PLAYER_ID AMOUNT",
    "admin_gift_format": "Format: create gift CODE TOKENS GOLD USES [HOURS]. At least one reward must be greater than zero.",
    "admin_item_format": "Format: grant item PLAYER_ID ITEM_ID AMOUNT",
    "admin_items_title": "RAZEN item catalogue:",
    "admin_items_empty": "No matching items were found.",
    "gift_code_exists": "That gift code already exists.",
    "gift_code_created": "Gift code created successfully.",
    "gift_code_invalid": "This gift code is invalid, expired, exhausted, or already redeemed by you.",
    "gift_code_redeemed": "Gift code redeemed. Your rewards have been added.",

}
