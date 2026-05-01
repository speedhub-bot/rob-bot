import logging
from typing import Any

from rob_bot.config import CRYPTOBOT_API_KEY, VIP_PRICE_STARS, VIP_PRICE_USDT
from rob_bot.database import load_user, set_vip

logger = logging.getLogger(__name__)


async def check_vip_status(user_id: int) -> dict[str, Any]:
    user = load_user(user_id)
    return {
        "is_vip": user.get("is_vip", False),
        "vip_expires": user.get("vip_expires"),
    }


def get_vip_info_text() -> str:
    return (
        "**VIP Membership**\n\n"
        "Benefits:\n"
        "- Priority queue (skip the line)\n"
        "- Unlimited daily checks\n"
        "- Faster processing\n"
        "- Priority support\n\n"
        "**Pricing:**\n"
        f"- Telegram Stars: {VIP_PRICE_STARS} Stars\n"
        f"- CryptoBot (USDT): ${VIP_PRICE_USDT}\n\n"
        "Duration: 30 days"
    )


async def process_stars_payment(user_id: int) -> bool:
    set_vip(user_id, duration_days=30)
    logger.info("VIP activated via Stars for user %d", user_id)
    return True


async def create_crypto_invoice(user_id: int) -> str | None:
    if not CRYPTOBOT_API_KEY:
        return None
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://pay.crypt.bot/api/createInvoice",
                headers={"Crypto-Pay-API-Token": CRYPTOBOT_API_KEY},
                json={
                    "asset": "USDT",
                    "amount": str(VIP_PRICE_USDT),
                    "description": f"VIP 30 days - User {user_id}",
                    "payload": str(user_id),
                    "paid_btn_name": "callback",
                    "paid_btn_url": "https://t.me/your_bot",
                },
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                data = await resp.json()
                if data.get("ok"):
                    return data["result"].get("bot_invoice_url")
    except Exception:
        logger.exception("CryptoBot invoice creation failed")
    return None


async def check_crypto_payment(invoice_id: str) -> bool:
    if not CRYPTOBOT_API_KEY:
        return False
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"https://pay.crypt.bot/api/getInvoices?invoice_ids={invoice_id}",
                headers={"Crypto-Pay-API-Token": CRYPTOBOT_API_KEY},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                data = await resp.json()
                if data.get("ok"):
                    items = data.get("result", {}).get("items", [])
                    if items and items[0].get("status") == "paid":
                        user_id = int(items[0].get("payload", "0"))
                        if user_id:
                            set_vip(user_id, duration_days=30)
                        return True
    except Exception:
        logger.exception("CryptoBot payment check failed")
    return False
