import logging
import time
import uuid

from pyrogram import Client, filters
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from rob_bot.database import can_check, increment_checks, load_user
from rob_bot.plugins.queue import QueueItem, check_queue
from rob_bot.utils.cookie_tools import (
    create_results_txt,
    create_results_zip,
    format_check_result,
    mass_check_cookies,
)
from rob_bot.utils.helpers import truncate
from rob_bot.utils.proxy_manager import proxy_manager
from rob_bot.utils.roblox_api import extract_cookies

logger = logging.getLogger(__name__)

WAITING_FOR_COOKIES: dict[int, str] = {}


def register_cookie_check_handlers(app: Client) -> None:

    @app.on_callback_query(filters.regex("^cookie_check$"))
    async def cookie_check_menu(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        allowed, reason = can_check(user_id)
        if not allowed:
            await callback.answer(reason, show_alert=True)
            return

        if check_queue.is_user_in_queue(user_id):
            await callback.answer("You already have a check in the queue!", show_alert=True)
            return

        WAITING_FOR_COOKIES[user_id] = "full_check"
        await callback.message.edit_text(
            "**Cookie Check**\n\n"
            f"Status: {reason}\n\n"
            "Send me a `.txt` file with cookies or paste cookies directly.\n"
            "Supported formats:\n"
            "- `_|WARNING...` (standard cookie)\n"
            "- One cookie per line\n\n"
            "The bot will check all data points including:\n"
            "Robux, RAP, Billing, Premium, Email, 2FA, PIN, "
            "Rare Items, Badges, Gamepasses, Groups, and more!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Cancel", callback_data="main_menu")]
            ]),
        )

    @app.on_message(filters.document & filters.private)
    async def handle_cookie_file(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        check_type = WAITING_FOR_COOKIES.get(user_id)
        if not check_type:
            return

        if not message.document.file_name.endswith(".txt"):
            await message.reply("Please send a `.txt` file.")
            return

        if message.document.file_size > 50 * 1024 * 1024:
            await message.reply("File too large. Maximum 50MB.")
            return

        status_msg = await message.reply("Downloading file...")
        try:
            file_path = await message.download()
            with open(file_path, "r", errors="ignore") as f:
                content = f.read()

            cookies = extract_cookies(content)
            if not cookies:
                await status_msg.edit_text("No valid cookies found in file.")
                WAITING_FOR_COOKIES.pop(user_id, None)
                return

            await _process_cookies(client, message, status_msg, user_id, cookies, check_type)
        except Exception:
            logger.exception("Error processing cookie file")
            await status_msg.edit_text("Error processing file. Please try again.")
        finally:
            WAITING_FOR_COOKIES.pop(user_id, None)

    @app.on_message(filters.text & filters.private & ~filters.command(["start", "menu", "ref", "profile", "ban", "unban", "post", "setproxy", "listproxy", "restart", "stats", "broadcast"]))
    async def handle_cookie_text(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        check_type = WAITING_FOR_COOKIES.get(user_id)
        if not check_type:
            return

        cookies = extract_cookies(message.text)
        if not cookies:
            return

        status_msg = await message.reply("Processing cookies...")
        try:
            await _process_cookies(client, message, status_msg, user_id, cookies, check_type)
        except Exception:
            logger.exception("Error processing cookies")
            await status_msg.edit_text("Error processing cookies. Please try again.")
        finally:
            WAITING_FOR_COOKIES.pop(user_id, None)


async def _process_cookies(
    client: Client,
    message: Message,
    status_msg: Message,
    user_id: int,
    cookies: list[str],
    check_type: str,
) -> None:
    allowed, reason = can_check(user_id)
    if not allowed:
        await status_msg.edit_text(f"Cannot check: {reason}")
        return

    user = load_user(user_id)
    params = user.get("check_params", {})
    output_format = user.get("output_format", {"txt": True, "zip": False})
    check_id = str(uuid.uuid4())[:8]

    cookies = list(set(cookies))
    total = len(cookies)

    await status_msg.edit_text(
        f"**Starting check...**\n"
        f"Cookies found: {total}\n"
        f"Duplicates removed: (deduped)\n"
        f"Queue position: Processing...\n\n"
        f"Progress: 0/{total} (0%)"
    )

    last_update = [time.time()]

    async def progress_callback(done: int, total_count: int, valid: int, invalid: int) -> None:
        now = time.time()
        if now - last_update[0] < 3 and done < total_count:
            return
        last_update[0] = now
        pct = int(done / total_count * 100)
        try:
            await status_msg.edit_text(
                f"**Checking cookies...**\n"
                f"Progress: {done}/{total_count} ({pct}%)\n"
                f"Valid: {valid} | Invalid: {invalid}\n\n"
                f"{'#' * (pct // 5)}{'.' * (20 - pct // 5)} {pct}%"
            )
        except Exception:
            pass

    proxy_getter = proxy_manager.get_proxy if proxy_manager.count > 0 else None

    results, invalid = await mass_check_cookies(
        cookies, params, proxy_getter=proxy_getter, progress_callback=progress_callback
    )

    increment_checks(user_id, valid=len(results), invalid=len(invalid))

    total_robux = sum(r.get("robux", 0) or 0 for r in results)
    total_rap = sum(r.get("rap", 0) or 0 for r in results)
    premium_count = sum(1 for r in results if r.get("premium"))
    rare_count = sum(1 for r in results if r.get("rare_items"))

    summary = (
        f"**Check Complete!**\n\n"
        f"Total: {total}\n"
        f"Valid: {len(results)}\n"
        f"Invalid: {len(invalid)}\n\n"
        f"Total Robux: R${total_robux:,}\n"
        f"Total RAP: R${total_rap:,}\n"
        f"Premium: {premium_count}\n"
        f"With Rare Items: {rare_count}\n\n"
    )

    await status_msg.edit_text(summary + "Generating results file...")

    if output_format.get("zip"):
        result_path = create_results_zip(results, invalid, check_id)
    else:
        result_path = create_results_txt(results, invalid, check_id)

    await status_msg.edit_text(summary)
    await client.send_document(
        chat_id=message.chat.id,
        document=str(result_path),
        caption=f"Results for check `{check_id}`",
    )
