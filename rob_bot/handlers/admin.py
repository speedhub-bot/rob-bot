import logging

from pyrogram import Client, filters
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from rob_bot.config import ADMINS
from rob_bot.database import (
    ban_user,
    get_all_user_ids,
    get_banned_users,
    get_stats,
    load_user,
    save_user,
    set_vip,
    unban_user,
)
from rob_bot.plugins.queue import check_queue
from rob_bot.utils.proxy_manager import proxy_manager

logger = logging.getLogger(__name__)


def is_admin(user_id: int) -> bool:
    return user_id in ADMINS


def register_admin_handlers(app: Client) -> None:

    @app.on_message(filters.command("ban") & filters.private)
    async def ban_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        args = message.text.split(maxsplit=2)
        if len(args) < 2:
            await message.reply("Usage: `/ban <user_id> [reason]`")
            return

        try:
            target_id = int(args[1])
        except ValueError:
            await message.reply("Invalid user ID.")
            return

        reason = args[2] if len(args) > 2 else "No reason"
        ban_user(target_id, reason)
        check_queue.clear_user(target_id)
        await message.reply(f"User `{target_id}` banned. Reason: {reason}")

    @app.on_message(filters.command("unban") & filters.private)
    async def unban_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: `/unban <user_id>`")
            return

        try:
            target_id = int(args[1])
        except ValueError:
            await message.reply("Invalid user ID.")
            return

        unban_user(target_id)
        await message.reply(f"User `{target_id}` unbanned.")

    @app.on_message(filters.command("stats") & filters.private)
    async def stats_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        stats = get_stats()
        queue_size = check_queue.total_size
        processing = check_queue.processing_count
        proxy_count = proxy_manager.count
        proxy_working = proxy_manager.working_count

        await message.reply(
            f"**Bot Statistics**\n\n"
            f"Users: {stats['total_users']}\n"
            f"VIP Users: {stats['vip_count']}\n"
            f"Banned Users: {stats['banned_count']}\n\n"
            f"Total Checks: {stats['total_checks']}\n"
            f"Valid Cookies: {stats['total_valid']}\n"
            f"Invalid Cookies: {stats['total_invalid']}\n\n"
            f"Queue: {queue_size} | Processing: {processing}\n"
            f"Proxies: {proxy_count} (Working: {proxy_working})"
        )

    @app.on_message(filters.command("broadcast") & filters.private)
    async def broadcast_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            await message.reply("Usage: `/broadcast <message>`")
            return

        text = args[1]
        user_ids = get_all_user_ids()
        sent = 0
        failed = 0

        status_msg = await message.reply(f"Broadcasting to {len(user_ids)} users...")

        for uid in user_ids:
            try:
                await client.send_message(uid, text)
                sent += 1
            except Exception:
                failed += 1

        await status_msg.edit_text(
            f"**Broadcast Complete**\n"
            f"Sent: {sent}\n"
            f"Failed: {failed}"
        )

    @app.on_message(filters.command("post") & filters.private)
    async def post_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        if not message.reply_to_message:
            await message.reply(
                "Reply to a message to broadcast it to all users.\n"
                "Usage: Reply to a message with `/post`"
            )
            return

        user_ids = get_all_user_ids()
        sent = 0
        failed = 0
        status_msg = await message.reply(f"Forwarding to {len(user_ids)} users...")

        for uid in user_ids:
            try:
                await message.reply_to_message.forward(uid)
                sent += 1
            except Exception:
                failed += 1

        await status_msg.edit_text(
            f"**Post Complete**\nSent: {sent} | Failed: {failed}"
        )

    @app.on_message(filters.command("setproxy") & filters.private)
    async def setproxy_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        if message.reply_to_message and message.reply_to_message.document:
            file_path = await message.reply_to_message.download()
            with open(file_path, "r") as f:
                lines = [line.strip() for line in f if line.strip()]
            count = proxy_manager.set_proxies(lines)
            await message.reply(f"Loaded {count} proxies from file.")
            return

        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            await message.reply(
                "Usage: `/setproxy <proxy_list>`\n"
                "Or reply to a .txt file with `/setproxy`"
            )
            return

        lines = [line.strip() for line in args[1].split("\n") if line.strip()]
        count = proxy_manager.set_proxies(lines)
        await message.reply(f"Loaded {count} proxies.")

    @app.on_message(filters.command("listproxy") & filters.private)
    async def listproxy_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        proxies = proxy_manager.get_all()
        if not proxies:
            await message.reply("No proxies loaded.")
            return

        text = "\n".join(proxies[:100])
        if len(proxies) > 100:
            text += f"\n... and {len(proxies) - 100} more"
        await message.reply(f"**Proxies ({len(proxies)}):**\n\n`{text}`")

    @app.on_message(filters.command("restart") & filters.private)
    async def restart_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        check_queue.clear_all()
        await message.reply("All queues cleared and checks restarted.")

    @app.on_message(filters.command("setvip") & filters.private)
    async def setvip_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        args = message.text.split()
        if len(args) < 2:
            await message.reply("Usage: `/setvip <user_id> [days]`")
            return

        try:
            target_id = int(args[1])
            days = int(args[2]) if len(args) > 2 else 30
        except ValueError:
            await message.reply("Invalid arguments.")
            return

        set_vip(target_id, days)
        await message.reply(f"VIP activated for user `{target_id}` ({days} days).")

    @app.on_message(filters.command("soob") & filters.private)
    async def soob_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        args = message.text.split(maxsplit=2)
        if len(args) < 3:
            await message.reply("Usage: `/soob <user_id> <message>`")
            return

        try:
            target_id = int(args[1])
        except ValueError:
            await message.reply("Invalid user ID.")
            return

        try:
            await client.send_message(target_id, args[2])
            await message.reply(f"Message sent to `{target_id}`.")
        except Exception as e:
            await message.reply(f"Failed to send message: {e}")

    @app.on_message(filters.command("banlist") & filters.private)
    async def banlist_handler(client: Client, message: Message) -> None:
        if not is_admin(message.from_user.id):
            return

        banned = get_banned_users()
        if not banned:
            await message.reply("No banned users.")
            return

        text = ""
        for u in banned[:50]:
            text += f"- `{u['user_id']}` | {u.get('username', '??')} | {u.get('ban_reason', 'N/A')}\n"
        if len(banned) > 50:
            text += f"\n... and {len(banned) - 50} more"
        await message.reply(f"**Banned Users ({len(banned)}):**\n\n{text}")
