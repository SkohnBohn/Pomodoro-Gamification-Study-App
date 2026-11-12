import os

# Load .env file if present (dev only, never committed)
def _load_dotenv():
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                os.environ.setdefault(key.strip(), val.strip())

_load_dotenv()

DEV_MODE = os.environ.get("POMODORO_DEV") == "1"

if DEV_MODE:
    BASE_DIR = os.path.expanduser("~/Desktop/Pomodoro/NEWUI")
    DB_NEWUI = os.path.expanduser("~/Desktop/Pomodoro/NEWUI/DB/pomodoro_sessions.db")
    DB_MAIN  = os.path.expanduser("~/Desktop/Pomodoro/DB/pomodoro_sessions.db")
else:
    BASE_DIR = os.path.join(os.path.expanduser("~"), ".pomodoro")
    DB_MAIN  = os.path.join(BASE_DIR, "pomodoro_sessions.db")
    DB_NEWUI = DB_MAIN

DB_FILE = DB_MAIN  # active DB — reassigned at runtime by _switch_db()

# App-bundle assets (ship with the repo)
BADGE_DIR = os.path.join(os.path.dirname(__file__), "badges")

# User settings — lives in the app data dir, survives git pull
if DEV_MODE:
    SETTINGS_FILE = os.path.expanduser("~/Desktop/Pomodoro/global_settings")
else:
    SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

SOUNDS_DIR    = os.path.join(os.path.dirname(__file__), "sounds")
SOUND_CLICK   = os.path.join(SOUNDS_DIR, "click.mp3")
ALARM_SOUND = os.path.join(BASE_DIR, "alarm.mp3")

LEVEL_THRESHOLDS = [
    25, 30, 40, 55, 75, 100, 130, 165, 205, 250,
    300, 355, 415, 480, 550, 630, 720, 820, 930, 1050,
]

SKILLS = ["SOZ", "SUR", "MATH", "JOURNAL", "TECH", "UNI", "DESIGN", "ORGA"]
SKILL_EMOJIS = {
    "SOZ": "🧠", "SUR": "🎨", "MATH": "📐",
    "JOURNAL": "📝", "TECH": "💻", "UNI": "🎓", "DESIGN": "✏️", "ORGA": "📋",
}
SKILL_THRESHOLDS = [
    5, 10, 20, 35, 55, 80, 110, 145, 185, 230,
    280, 335, 395, 460, 530, 605, 685, 770, 860, 955,
]

STAT_THRESHOLDS = {
    "hours":    [5, 10, 25, 50, 100, 250, 500, 750, 1000, 1300, 1600, 2000, 2500],
    "minutes":  [20, 60, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000, 250000],
    "sessions": [1, 3, 5, 10, 25, 50, 100, 250, 500, 2000, 5000, 10000],
    "over30":   [1, 3, 5, 10, 25, 50, 100, 250, 500, 2000, 5000, 10000],
    "over60":   [1, 3, 5, 10, 25, 50, 100, 250, 500, 2000, 5000, 10000],
}
