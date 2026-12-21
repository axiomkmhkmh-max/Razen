"""English player-facing strings."""

MESSAGES = {
    "welcome": "Welcome to RAZEN. Send “begin adventure” to create your character.",
    "registration_name": "Choose a name for your mage.",
    "registration_complete": "Your character is ready. Send “my world” to view your profile, then “grimoire ceremony” to receive a grimoire.",
    "profile_missing": "You do not have a character yet. Send “begin adventure” to start.",
    "profile": "🌍 My World\nName: {name}\nLevel: {level}\nGrimoire: {grimoire}\nAffinity: {affinity}",
    "unknown": "I couldn't recognize that phrase. Send “help” for available phrases.",
    "help": (
        "RAZEN help\n"
        "begin adventure — create a character\n"
        "my world — view your character\n"
        "grimoire ceremony — receive a random grimoire\n"
        "help — show this message"
    ),
    "name_invalid": "Your name must be between 2 and 24 characters. Try another name.",
    "name_taken": "That name is currently unavailable. Please choose another.",
    "grimoire_awarded": "📖 Grimoire ceremony complete!\nGrimoire: {rarity}\nMagic affinity: {affinity}",
    "grimoire_existing": "Your grimoire is already registered. You cannot roll again.",
    "grimoire_retry": "The grimoire could not be saved. Please try again.",
}
