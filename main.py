import logging
import sys
from pathlib import Path

from pyrogram import Client, idle

from rob_bot.config import API_HASH, API_ID, BOT_TOKEN, DATA_DIR, LOGS_DIR
from rob_bot.handlers.admin import register_admin_handlers
from rob_bot.handlers.cookie_check import register_cookie_check_handlers
from rob_bot.handlers.game_check import register_game_check_handlers
from rob_bot.handlers.profile import register_profile_handlers
from rob_bot.handlers.start import register_start_handlers
from rob_bot.handlers.tools import register_tools_handlers
from rob_bot.utils.proxy_manager import proxy_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOGS_DIR / "bot.log"),
    ],
)
logger = logging.getLogger(__name__)


def create_app() -> Client:
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN not set. Please set it in .env or environment variables.")
        sys.exit(1)
    if not API_ID or not API_HASH:
        logger.error("API_ID and API_HASH not set. Please set them in .env or environment variables.")
        sys.exit(1)

    app = Client(
        name="rob_bot",
        api_id=API_ID,
        api_hash=API_HASH,
        bot_token=BOT_TOKEN,
        workdir=str(DATA_DIR),
    )

    register_start_handlers(app)
    register_cookie_check_handlers(app)
    register_game_check_handlers(app)
    register_tools_handlers(app)
    register_profile_handlers(app)
    register_admin_handlers(app)

    proxy_manager.load_proxies()
    logger.info("Proxies loaded: %d", proxy_manager.count)

    return app


async def main() -> None:
    app = create_app()
    await app.start()
    logger.info("Rob Bot started successfully!")
    await idle()
    await app.stop()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
