"""English player-facing strings."""

MESSAGES = {
    "welcome": "Welcome to RAZEN. Send “begin adventure” to create your character.",
    "registration_name": "Choose a name for your mage.",
    "registration_complete": "Your character is ready. Send “my world” to view your profile.",
    "profile_missing": "You do not have a character yet. Send “begin adventure” to start.",
    "profile": "🌍 My World\nName: {name}\nLevel: {level}\nGrimoire: Not yet received",
    "unknown": "I couldn't recognize that phrase. Send “help” for available phrases.",
    "help": (
        "RAZEN help\n"
        "begin adventure — create a character\n"
        "my world — view your character\n"
        "help — show this message"
    ),
    "name_invalid": "Your name must be between 2 and 24 characters. Try another name.",
    "name_taken": "That name is currently unavailable. Please choose another.",
}
