import logging
from datetime import datetime, timezone

import aiohttp

from rob_bot.config import DISCORD_WEBHOOK_URL

logger = logging.getLogger(__name__)


def time_ago(iso_date: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        diff = datetime.now(timezone.utc) - dt
        days = diff.days
        if days > 365:
            return f"{days // 365}y {(days % 365) // 30}m ago"
        if days > 30:
            return f"{days // 30}m {days % 30}d ago"
        if days > 0:
            return f"{days}d ago"
        hours = diff.seconds // 3600
        if hours > 0:
            return f"{hours}h ago"
        minutes = diff.seconds // 60
        return f"{minutes}min ago"
    except Exception:
        return "??"


def truncate(text: str, max_len: int = 4000) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len - 20] + "\n... (truncated)"


def format_number(n: int | float) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(int(n))


async def send_discord_webhook(content: str, username: str = "Rob Bot") -> bool:
    if not DISCORD_WEBHOOK_URL:
        return False
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                DISCORD_WEBHOOK_URL,
                json={"content": content, "username": username},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                return resp.status in (200, 204)
    except Exception:
        logger.warning("Discord webhook failed")
        return False
