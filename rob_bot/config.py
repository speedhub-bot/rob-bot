import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
USERS_DIR = DATA_DIR / "users"
COOKIES_DIR = DATA_DIR / "cookies"
RESULTS_DIR = DATA_DIR / "results"
LOGS_DIR = DATA_DIR / "logs"

for d in (DATA_DIR, USERS_DIR, COOKIES_DIR, RESULTS_DIR, LOGS_DIR):
    d.mkdir(parents=True, exist_ok=True)

API_ID = int(os.getenv("API_ID", "31206680"))
API_HASH = os.getenv("API_HASH", "39d0b0430309434e7ab02ab1742dd170")
BOT_TOKEN = os.getenv("BOT_TOKEN", "8482556356:AAFYFKTA_FFFpAaz2tRsgKtalbOrwptPkVY")
ADMINS = [int(x) for x in os.getenv("ADMINS", "5944410248").split(",") if x.strip()]

CRYPTOBOT_API_KEY = os.getenv("CRYPTOBOT_API_KEY", "")
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")

FREE_DAILY_CHECKS = 5
VIP_PRICE_STARS = 100
VIP_PRICE_USDT = 5.0
REFERRAL_BONUS_CHECKS = 3
MAX_CONCURRENT_CHECKS = 50
MAX_RETRY_ATTEMPTS = 5
PROXY_ROTATION_ENABLED = True
COOKIE_PATTERN = r'_\|(?:_|[^\s\r\n]*?\|_)\S{100,}'

SUPPORTED_GAMES = {
    "Adopt Me": {"game_id": 920587237, "universe_id": 0},
    "Blox Fruits": {"game_id": 2753915549, "universe_id": 0},
    "BedWars": {"game_id": 6872265039, "universe_id": 0},
    "Pet Simulator 99": {"game_id": 8737899170, "universe_id": 0},
    "Jailbreak": {"game_id": 606849621, "universe_id": 0},
    "Murder Mystery 2": {"game_id": 142823291, "universe_id": 0},
    "Bee Swarm Simulator": {"game_id": 1537690962, "universe_id": 0},
    "Anime Adventures": {"game_id": 8304191830, "universe_id": 0},
    "Anime Vanguards": {"game_id": 0, "universe_id": 0},
    "Tower Defense Simulator": {"game_id": 3260590327, "universe_id": 0},
    "Royal High": {"game_id": 735030788, "universe_id": 0},
    "Blade Ball": {"game_id": 13772394625, "universe_id": 0},
    "Grow a Garden": {"game_id": 111530421351096, "universe_id": 0},
    "Steal a Brainrot": {"game_id": 109983668079237, "universe_id": 0},
    "King Legacy": {"game_id": 4520749081, "universe_id": 0},
    "Brookhaven": {"game_id": 4924922222, "universe_id": 0},
    "Arsenal": {"game_id": 286090429, "universe_id": 0},
    "Shindo Life": {"game_id": 4616652839, "universe_id": 0},
    "YBA": {"game_id": 2809202155, "universe_id": 0},
    "AUT": {"game_id": 6544237929, "universe_id": 0},
    "GPO": {"game_id": 5765301691, "universe_id": 0},
    "Da Hood": {"game_id": 2788229376, "universe_id": 0},
    "Doors": {"game_id": 6516141723, "universe_id": 0},
    "Creatures of Sonaria": {"game_id": 5233782396, "universe_id": 0},
    "Funky Friday": {"game_id": 6427024349, "universe_id": 0},
    "Islands": {"game_id": 4985398134, "universe_id": 0},
    "Deepwoken": {"game_id": 4111023553, "universe_id": 0},
    "Starving Artists": {"game_id": 7637554026, "universe_id": 0},
    "Kaizen": {"game_id": 0, "universe_id": 0},
    "Sols RNG": {"game_id": 15532962292, "universe_id": 0},
}

RARE_ITEMS = {
    "Headless Horseman": 134082579,
    "Korblox Deathspeaker": 139560718,
    "Dominus Empyreus": 1049054,
    "Dominus Infernus": 31101391,
    "Dominus Rex": 250395631,
    "Dominus Frigidus": 48545806,
    "Dominus Aureus": 1382167,
    "Sparkle Time Valkyrie": 1365767,
    "Violet Valkyrie": 1577349,
    "Dark Valkyrie": 13946230,
}

CHECK_PARAMS_DEFAULT = {
    "balance": True,
    "pending": True,
    "rap": True,
    "billing": True,
    "cards": True,
    "premium": True,
    "email": True,
    "phone": True,
    "pin": True,
    "twofa": True,
    "rare_items": True,
    "badges": True,
    "gamepasses": True,
    "group_balance": True,
    "place_visits": True,
    "country": True,
    "donate_year": True,
    "donate_all_time": True,
    "friends": True,
    "followers": True,
    "age_group": True,
    "verified_age": True,
    "verified_voice": True,
    "sessions": True,
    "inventory_privacy": True,
    "trade_privacy": True,
    "can_trade": True,
    "bundles": True,
    "favorite_places": True,
    "weekly_playtime": True,
    "roblox_badges": True,
    "registration_date": True,
    "display_name": True,
}
