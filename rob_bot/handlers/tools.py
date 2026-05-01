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

from rob_bot.config import RESULTS_DIR
from rob_bot.database import can_check
from rob_bot.utils.cookie_tools import (
    refresh_cookies_bulk,
    sort_cookies,
    split_cookies,
    validate_cookies_bulk,
)
from rob_bot.utils.proxy_manager import proxy_manager
from rob_bot.utils.roblox_api import extract_cookies

logger = logging.getLogger(__name__)

WAITING_FOR_TOOL: dict[int, str] = {}
TOOL_FILES: dict[int, list[str]] = {}


def register_tools_handlers(app: Client) -> None:

    # --- Valid Checker ---
    @app.on_callback_query(filters.regex("^valid_checker$"))
    async def valid_checker_menu(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        allowed, reason = can_check(user_id)
        if not allowed:
            await callback.answer(reason, show_alert=True)
            return

        WAITING_FOR_TOOL[user_id] = "validate"
        await callback.message.edit_text(
            "**Cookie Validator**\n\n"
            "Send a `.txt` file with cookies or paste them directly.\n"
            "The bot will quickly check if each cookie is valid or invalid.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Cancel", callback_data="main_menu")]
            ]),
        )

    # --- Cookie Refresh ---
    @app.on_callback_query(filters.regex("^cookie_refresh$"))
    async def cookie_refresh_menu(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        allowed, reason = can_check(user_id)
        if not allowed:
            await callback.answer(reason, show_alert=True)
            return

        WAITING_FOR_TOOL[user_id] = "refresh"
        await callback.message.edit_text(
            "**Cookie Refresher**\n\n"
            "Send a `.txt` file with cookies or paste them directly.\n"
            "The bot will refresh each cookie to generate new ones.\n\n"
            "Note: Original cookies will be invalidated after refresh.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Cancel", callback_data="main_menu")]
            ]),
        )

    # --- Cookie Sorter ---
    @app.on_callback_query(filters.regex("^cookie_sorter$"))
    async def cookie_sorter_menu(client: Client, callback: CallbackQuery) -> None:
        WAITING_FOR_TOOL[callback.from_user.id] = "sort"
        TOOL_FILES[callback.from_user.id] = []
        await callback.message.edit_text(
            "**Cookie Sorter**\n\n"
            "Send multiple `.txt` files with cookies.\n"
            "The bot will merge all cookies and remove duplicates.\n\n"
            "Send files one by one, then click 'Done' when finished.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Done - Merge Files", callback_data="sort_done")],
                [InlineKeyboardButton("Cancel", callback_data="main_menu")],
            ]),
        )

    @app.on_callback_query(filters.regex("^sort_done$"))
    async def sort_done(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        files = TOOL_FILES.get(user_id, [])
        if not files:
            await callback.answer("No files uploaded yet!", show_alert=True)
            return

        status_msg = await callback.message.edit_text("Merging and sorting cookies...")
        unique_cookies, total_count = await sort_cookies(files)

        check_id = str(uuid.uuid4())[:8]
        result_path = RESULTS_DIR / f"sorted_{check_id}.txt"
        with open(result_path, "w") as f:
            f.write("\n".join(unique_cookies))

        await status_msg.edit_text(
            f"**Sort Complete!**\n\n"
            f"Total cookies found: {total_count}\n"
            f"Unique cookies: {len(unique_cookies)}\n"
            f"Duplicates removed: {total_count - len(unique_cookies)}"
        )
        await client.send_document(
            chat_id=callback.message.chat.id,
            document=str(result_path),
            caption=f"Sorted cookies (`{check_id}`)",
        )
        WAITING_FOR_TOOL.pop(user_id, None)
        TOOL_FILES.pop(user_id, None)

    # --- Cookie Splitter ---
    @app.on_callback_query(filters.regex("^cookie_splitter$"))
    async def cookie_splitter_menu(client: Client, callback: CallbackQuery) -> None:
        WAITING_FOR_TOOL[callback.from_user.id] = "split"
        await callback.message.edit_text(
            "**Cookie Splitter**\n\n"
            "Send a `.txt` file with cookies.\n"
            "The bot will split them into individual files (100 cookies each).",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Cancel", callback_data="main_menu")]
            ]),
        )

    # --- Proxy Tools ---
    @app.on_callback_query(filters.regex("^proxy_tools$"))
    async def proxy_tools_menu(client: Client, callback: CallbackQuery) -> None:
        count = proxy_manager.count
        working = proxy_manager.working_count
        await callback.message.edit_text(
            f"**Proxy Tools**\n\n"
            f"Loaded: {count}\n"
            f"Working: {working}\n\n"
            "Select an action:",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("Check Proxies", callback_data="proxy_check"),
                    InlineKeyboardButton("Load Proxies", callback_data="proxy_load"),
                ],
                [
                    InlineKeyboardButton("View Proxies", callback_data="proxy_view"),
                ],
                [InlineKeyboardButton("Back to Menu", callback_data="main_menu")],
            ]),
        )

    @app.on_callback_query(filters.regex("^proxy_check$"))
    async def proxy_check(client: Client, callback: CallbackQuery) -> None:
        if proxy_manager.count == 0:
            await callback.answer("No proxies loaded!", show_alert=True)
            return

        status_msg = await callback.message.edit_text(
            f"Checking {proxy_manager.count} proxies..."
        )

        last_update = [time.time()]

        async def progress(proxy, ok, done, total):
            now = time.time()
            if now - last_update[0] < 3 and done < total:
                return
            last_update[0] = now
            try:
                await status_msg.edit_text(
                    f"Checking proxies: {done}/{total}\n"
                    f"Working: {sum(1 for _ in range(done) if ok)} ..."
                )
            except Exception:
                pass

        working, dead = await proxy_manager.check_all_proxies(callback=progress)
        await status_msg.edit_text(
            f"**Proxy Check Complete!**\n\n"
            f"Total: {len(working) + len(dead)}\n"
            f"Working: {len(working)}\n"
            f"Dead: {len(dead)}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Back", callback_data="proxy_tools")]
            ]),
        )

    @app.on_callback_query(filters.regex("^proxy_load$"))
    async def proxy_load(client: Client, callback: CallbackQuery) -> None:
        WAITING_FOR_TOOL[callback.from_user.id] = "proxy_upload"
        await callback.message.edit_text(
            "**Load Proxies**\n\n"
            "Send a `.txt` file with proxies.\n\n"
            "Supported formats:\n"
            "- `protocol://user:pass@ip:port`\n"
            "- `protocol://ip:port:user:pass`\n"
            "- `protocol://ip:port`\n"
            "- `ip:port`\n\n"
            "Supported protocols: http, https, socks4, socks5",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Cancel", callback_data="proxy_tools")]
            ]),
        )

    @app.on_callback_query(filters.regex("^proxy_view$"))
    async def proxy_view(client: Client, callback: CallbackQuery) -> None:
        proxies = proxy_manager.get_all()
        if not proxies:
            await callback.answer("No proxies loaded!", show_alert=True)
            return
        text = "\n".join(proxies[:50])
        if len(proxies) > 50:
            text += f"\n... and {len(proxies) - 50} more"
        await callback.message.edit_text(
            f"**Loaded Proxies ({len(proxies)}):**\n\n`{text}`",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Back", callback_data="proxy_tools")]
            ]),
        )

    # --- Transaction Check ---
    @app.on_callback_query(filters.regex("^transaction_check$"))
    async def transaction_check_menu(client: Client, callback: CallbackQuery) -> None:
        user_id = callback.from_user.id
        allowed, reason = can_check(user_id)
        if not allowed:
            await callback.answer(reason, show_alert=True)
            return

        WAITING_FOR_TOOL[user_id] = "transaction"
        await callback.message.edit_text(
            "**Transaction Analysis**\n\n"
            "Send a `.txt` file with cookies or paste a single cookie.\n"
            "The bot will analyze the account's transaction history.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Cancel", callback_data="main_menu")]
            ]),
        )

    # --- File handler for tools ---
    @app.on_message(filters.document & filters.private, group=1)
    async def handle_tool_file(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        tool = WAITING_FOR_TOOL.get(user_id)
        if not tool:
            return

        if not message.document.file_name.endswith(".txt"):
            await message.reply("Please send a `.txt` file.")
            return

        file_path = await message.download()
        with open(file_path, "r", errors="ignore") as f:
            content = f.read()

        if tool == "sort":
            TOOL_FILES.setdefault(user_id, []).append(content)
            cookie_count = len(extract_cookies(content))
            file_count = len(TOOL_FILES[user_id])
            await message.reply(
                f"File {file_count} added ({cookie_count} cookies found).\n"
                "Send more files or click 'Done'."
            )
            return

        cookies = extract_cookies(content)
        if not cookies:
            await message.reply("No valid cookies found.")
            return

        if tool == "validate":
            await _run_validate(client, message, user_id, cookies)
        elif tool == "refresh":
            await _run_refresh(client, message, user_id, cookies)
        elif tool == "split":
            await _run_split(client, message, user_id, cookies)
        elif tool == "proxy_upload":
            lines = [line.strip() for line in content.split("\n") if line.strip()]
            count = proxy_manager.set_proxies(lines)
            await message.reply(f"Loaded {count} proxies.")
            WAITING_FOR_TOOL.pop(user_id, None)
        elif tool == "transaction":
            await _run_transaction(client, message, user_id, cookies)

        if tool != "sort":
            WAITING_FOR_TOOL.pop(user_id, None)

    @app.on_message(filters.text & filters.private & ~filters.command(["start", "menu", "ref", "profile", "ban", "unban", "post", "setproxy", "listproxy", "restart", "stats", "broadcast"]), group=1)
    async def handle_tool_text(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        tool = WAITING_FOR_TOOL.get(user_id)
        if not tool or tool in ("sort", "proxy_upload"):
            return

        cookies = extract_cookies(message.text)
        if not cookies:
            return

        if tool == "validate":
            await _run_validate(client, message, user_id, cookies)
        elif tool == "refresh":
            await _run_refresh(client, message, user_id, cookies)
        elif tool == "split":
            await _run_split(client, message, user_id, cookies)
        elif tool == "transaction":
            await _run_transaction(client, message, user_id, cookies)

        WAITING_FOR_TOOL.pop(user_id, None)


async def _run_validate(client: Client, message: Message, user_id: int, cookies: list[str]) -> None:
    cookies = list(set(cookies))
    status_msg = await message.reply(f"Validating {len(cookies)} cookies...")
    last_update = [time.time()]

    async def progress(done, total, valid, invalid):
        now = time.time()
        if now - last_update[0] < 3 and done < total:
            return
        last_update[0] = now
        pct = int(done / total * 100)
        try:
            await status_msg.edit_text(
                f"Validating: {done}/{total} ({pct}%)\n"
                f"Valid: {valid} | Invalid: {invalid}"
            )
        except Exception:
            pass

    proxy_getter = proxy_manager.get_proxy if proxy_manager.count > 0 else None
    valid, invalid = await validate_cookies_bulk(cookies, proxy_getter, progress)

    check_id = str(uuid.uuid4())[:8]
    result_path = RESULTS_DIR / f"valid_{check_id}.txt"
    with open(result_path, "w") as f:
        f.write("\n".join(valid))

    await status_msg.edit_text(
        f"**Validation Complete!**\n\n"
        f"Total: {len(cookies)}\n"
        f"Valid: {len(valid)}\n"
        f"Invalid: {len(invalid)}"
    )
    if valid:
        await client.send_document(
            chat_id=message.chat.id,
            document=str(result_path),
            caption=f"Valid cookies (`{check_id}`)",
        )


async def _run_refresh(client: Client, message: Message, user_id: int, cookies: list[str]) -> None:
    cookies = list(set(cookies))
    status_msg = await message.reply(f"Refreshing {len(cookies)} cookies...")
    last_update = [time.time()]

    async def progress(done, total, refreshed, failed):
        now = time.time()
        if now - last_update[0] < 3 and done < total:
            return
        last_update[0] = now
        pct = int(done / total * 100)
        try:
            await status_msg.edit_text(
                f"Refreshing: {done}/{total} ({pct}%)\n"
                f"Refreshed: {refreshed} | Failed: {failed}"
            )
        except Exception:
            pass

    proxy_getter = proxy_manager.get_proxy if proxy_manager.count > 0 else None
    refreshed, failed = await refresh_cookies_bulk(cookies, proxy_getter, progress)

    check_id = str(uuid.uuid4())[:8]
    result_path = RESULTS_DIR / f"refreshed_{check_id}.txt"
    with open(result_path, "w") as f:
        for old, new in refreshed:
            f.write(f"{new}\n")

    await status_msg.edit_text(
        f"**Refresh Complete!**\n\n"
        f"Total: {len(cookies)}\n"
        f"Refreshed: {len(refreshed)}\n"
        f"Failed: {len(failed)}"
    )
    if refreshed:
        await client.send_document(
            chat_id=message.chat.id,
            document=str(result_path),
            caption=f"Refreshed cookies (`{check_id}`)",
        )


async def _run_split(client: Client, message: Message, user_id: int, cookies: list[str]) -> None:
    cookies = list(set(cookies))
    chunks = await split_cookies(cookies, 100)
    check_id = str(uuid.uuid4())[:8]

    await message.reply(
        f"Splitting {len(cookies)} cookies into {len(chunks)} files (100 each)..."
    )

    for i, chunk in enumerate(chunks):
        path = RESULTS_DIR / f"split_{check_id}_part{i+1}.txt"
        with open(path, "w") as f:
            f.write("\n".join(chunk))
        await client.send_document(
            chat_id=message.chat.id,
            document=str(path),
            caption=f"Part {i+1}/{len(chunks)} ({len(chunk)} cookies)",
        )


async def _run_transaction(client: Client, message: Message, user_id: int, cookies: list[str]) -> None:
    import aiohttp
    from rob_bot.utils.roblox_api import get_transactions_year, validate_cookie

    cookie = cookies[0]
    status_msg = await message.reply("Analyzing transactions...")

    async with aiohttp.ClientSession() as session:
        proxy = proxy_manager.get_random_proxy()
        auth = await validate_cookie(session, cookie, proxy)
        if not auth:
            await status_msg.edit_text("Invalid cookie.")
            return

        rbx_user_id = auth.get("id", 0)
        username = auth.get("name", "??")
        txn = await get_transactions_year(session, rbx_user_id, cookie, proxy)

        all_time_total = 0
        cursor = ""
        while True:
            url = f"https://economy.roblox.com/v2/users/{rbx_user_id}/transactions?transactionType=2&limit=100"
            if cursor:
                url += f"&cursor={cursor}"
            headers = {
                "Cookie": f".ROBLOSECURITY={cookie}",
                "Accept": "application/json",
            }
            try:
                async with session.get(url, headers=headers, proxy=proxy, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        break
                    data = await resp.json(content_type=None)
                    for item in data.get("data", []):
                        amount = item.get("currency", {}).get("amount", 0)
                        all_time_total += abs(amount)
                    cursor = data.get("nextPageCursor", "")
                    if not cursor:
                        break
            except Exception:
                break

        await status_msg.edit_text(
            f"**Transaction Analysis**\n\n"
            f"Username: {username}\n"
            f"User ID: {rbx_user_id}\n\n"
            f"Pending Robux: R${txn.get('pending', 0):,}\n"
            f"Donated (Year): R${txn.get('donate_year', 0):,}\n"
            f"Donated (All Time): R${all_time_total:,}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Back to Menu", callback_data="main_menu")]
            ]),
        )
