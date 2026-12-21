"""English player-facing strings."""

MESSAGES = {
    "welcome": "Welcome to RAZEN. Send “begin adventure” to create your character.",
    "registration_name": "Choose a name for your mage.",
    "registration_complete": "Your character is ready. Send “my world”, then begin the grimoire ceremony.",
    "profile_missing": "You do not have a character yet. Send “begin adventure” to start.",
    "profile": "🌍 My World\nName: {name}\nLevel: {level}\nExperience: {xp}\nGrimoire: {grimoire}\nAffinity: {affinity}",
    "unknown": "I couldn't recognize that phrase. Send “help” for available phrases.",
    "help": (
        "RAZEN help\n"
        "begin adventure — create a character\n"
        "my world — view your character\n"
        "grimoire ceremony — receive a random grimoire\n"
        "train magic — gain experience\n"
        "spellbook — view unlocked spells\n"
        "start battle — begin a test encounter\n"
        "strike / guard / cast fire_bolt — choose a combat action\n"
        "explore / emerald forest / ancient ruins — explore the world\n"
        "create squad NAME / join squad NAME / my squad — squad system\n"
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
    "battle_started": "The battle begins!\nYour HP: {hp}\nEnemy HP: {enemy_hp}\nChoose “strike”, “guard” or “cast SPELL_KEY”.",
    "battle_exists": "You already have an active battle. Enemy HP: {hp}. Choose your next action.",
    "no_battle": "You have no active battle. Send “start battle”.",
    "unknown_spell": "That spell is not available for your current grimoire or level.",
    "battle_strike": "Strike resolved.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_guard": "Guard stance used.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_spell": "Spell cast.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_low_mana": "You do not have enough mana to cast that spell.",
    "battle_healed": "Healing spell used.\nYour HP: {hp} | Enemy HP: {enemy_hp} | Mana: {mana}",
    "battle_victory": "Victory! The enemy is defeated. You gained 45 experience.",
    "battle_defeat": "You lost this battle. Send “start battle” to try again.",
    "explored": "You travelled to {region}.\nExplorations recorded in the shared world: {total}\nCurrent level: {level}",
    "squad_created": "Squad created. You are its leader.",
    "squad_joined": "You joined the squad.",
    "squad_failed": "Squad creation or joining failed. Check the name or squad capacity.",
    "no_squad": "You are not a member of a squad yet.",
    "inventory_title": "Inventory and wallet | Gold: {gold}\\nItems and resources:",
    "gathered": "You gathered resources in {region}: {resource} × {amount}\\nCurrent level: {level}",
    "dungeon_cleared": "Dungeon {dungeon} cleared!\\nXP: +{xp} | Gold: +{gold}",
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
    "listing_format": "Format: sell ITEM_KEY QUANTITY PRICE",\n    "craft_help": "Craft with: craft mana_potion or craft reinforced_core",
    "purchase_ok": "Purchase completed.",
    "purchase_failed": "Purchase failed; check the listing or your gold balance.",
    "squad_info": "Squad: {name}\nMembers: {members}/5\nReputation: {reputation}",
}
