import logging
import time
import uuid

import aiohttp
from pyrogram import Client, filters
from pyrogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from rob_bot.config import RESULTS_DIR, SUPPORTED_GAMES
from rob_bot.database import can_check, increment_checks, load_user, save_user
from rob_bot.utils.proxy_manager import proxy_manager
from rob_bot.utils.roblox_api import (
    check_user_badges,
    extract_cookies,
    get_game_badges,
    get_game_gamepasses,
    get_universe_id,
    validate_cookie,
)

logger = logging.getLogger(__name__)

WAITING_FOR_GAME_COOKIES: dict[int, str] = {}


def _build_game_keyboard(page: int = 0, per_page: int = 8) -> InlineKeyboardMarkup:
    games = list(SUPPORTED_GAMES.keys())
    start = page * per_page
    end = start + per_page
    page_games = games[start:end]
    total_pages = (len(games) + per_page - 1) // per_page

    buttons = []
    row: list[InlineKeyboardButton] = []
    for game in page_games:
        row.append(InlineKeyboardButton(game, callback_data=f"game_{game}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton("< Prev", callback_data=f"game_page_{page - 1}"))
    nav_row.append(InlineKeyboardButton(f"{page + 1}/{total_pages}", callback_data="noop"))
    if end < len(games):
        nav_row.append(InlineKeyboardButton("Next >", callback_data=f"game_page_{page + 1}"))
    buttons.append(nav_row)
    buttons.append([InlineKeyboardButton("Back to Menu", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)


def register_game_check_handlers(app: Client) -> None:

    @app.on_callback_query(filters.regex("^game_check$"))
    async def game_check_menu(client: Client, callback: CallbackQuery) -> None:
        await callback.message.edit_text(
            "**Game-Specific Check**\n\n"
            "Select a game to check cookies against.\n"
            "The bot will verify game badges and gamepasses for each cookie.",
            reply_markup=_build_game_keyboard(0),
        )

    @app.on_callback_query(filters.regex(r"^game_page_(\d+)$"))
    async def game_page(client: Client, callback: CallbackQuery) -> None:
        page = int(callback.data.split("_")[-1])
        await callback.message.edit_reply_markup(
            reply_markup=_build_game_keyboard(page),
        )

    @app.on_callback_query(filters.regex(r"^game_(.+)$") & ~filters.regex(r"^game_page_"))
    async def game_selected(client: Client, callback: CallbackQuery) -> None:
        game_name = callback.data.replace("game_", "", 1)
        if game_name not in SUPPORTED_GAMES:
            await callback.answer("Game not found!", show_alert=True)
            return

        user_id = callback.from_user.id
        allowed, reason = can_check(user_id)
        if not allowed:
            await callback.answer(reason, show_alert=True)
            return

        WAITING_FOR_GAME_COOKIES[user_id] = game_name
        game_info = SUPPORTED_GAMES[game_name]
        await callback.message.edit_text(
            f"**Game Check: {game_name}**\n\n"
            f"Game ID: `{game_info['game_id']}`\n\n"
            "Send me a `.txt` file with cookies or paste cookies directly.\n"
            "The bot will check game-specific badges and gamepasses.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Cancel", callback_data="game_check")]
            ]),
        )

    @app.on_message(filters.document & filters.private)
    async def handle_game_cookie_file(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        game_name = WAITING_FOR_GAME_COOKIES.get(user_id)
        if not game_name:
            return

        if not message.document.file_name.endswith(".txt"):
            await message.reply("Please send a `.txt` file.")
            return

        status_msg = await message.reply("Downloading file...")
        try:
            file_path = await message.download()
            with open(file_path, "r", errors="ignore") as f:
                content = f.read()

            cookies = extract_cookies(content)
            if not cookies:
                await status_msg.edit_text("No valid cookies found.")
                WAITING_FOR_GAME_COOKIES.pop(user_id, None)
                return

            await _process_game_check(
                client, message, status_msg, user_id, cookies, game_name
            )
        except Exception:
            logger.exception("Error in game check")
            await status_msg.edit_text("Error processing. Please try again.")
        finally:
            WAITING_FOR_GAME_COOKIES.pop(user_id, None)

    @app.on_message(filters.text & filters.private & ~filters.command(["start", "menu", "ref", "profile", "ban", "unban", "post", "setproxy", "listproxy", "restart", "stats", "broadcast"]))
    async def handle_game_cookie_text(client: Client, message: Message) -> None:
        user_id = message.from_user.id
        game_name = WAITING_FOR_GAME_COOKIES.get(user_id)
        if not game_name:
            return

        cookies = extract_cookies(message.text)
        if not cookies:
            return

        status_msg = await message.reply("Processing cookies...")
        try:
            await _process_game_check(
                client, message, status_msg, user_id, cookies, game_name
            )
        except Exception:
            logger.exception("Error in game check")
            await status_msg.edit_text("Error processing. Please try again.")
        finally:
            WAITING_FOR_GAME_COOKIES.pop(user_id, None)


async def _process_game_check(
    client: Client,
    message: Message,
    status_msg: Message,
    user_id: int,
    cookies: list[str],
    game_name: str,
) -> None:
    game_info = SUPPORTED_GAMES[game_name]
    game_id = game_info["game_id"]
    check_id = str(uuid.uuid4())[:8]
    cookies = list(set(cookies))
    total = len(cookies)

    await status_msg.edit_text(
        f"**Game Check: {game_name}**\n"
        f"Cookies: {total}\n"
        f"Resolving game data..."
    )

    async with aiohttp.ClientSession() as session:
        universe_id = game_info.get("universe_id") or await get_universe_id(session, game_id)
        if not universe_id:
            await status_msg.edit_text(f"Could not resolve universe ID for {game_name}.")
            return

        await status_msg.edit_text(
            f"**Game Check: {game_name}**\n"
            f"Fetching game badges & gamepasses..."
        )

        game_badges = await get_game_badges(session, universe_id)
        game_passes = await get_game_gamepasses(session, universe_id)

        badge_ids = [b["id"] for b in game_badges if "id" in b]
        badge_names = {b["id"]: b.get("name", "??") for b in game_badges}
        pass_names = {p.get("id", p.get("gamePassId", 0)): p.get("name", "??") for p in game_passes}

        results = []
        invalid_count = 0
        last_update = [time.time()]

        for idx, cookie in enumerate(cookies):
            proxy = proxy_manager.get_random_proxy()
            auth = await validate_cookie(session, cookie, proxy)
            if not auth:
                invalid_count += 1
                now = time.time()
                if now - last_update[0] >= 3:
                    last_update[0] = now
                    pct = int((idx + 1) / total * 100)
                    try:
                        await status_msg.edit_text(
                            f"**Game Check: {game_name}**\n"
                            f"Progress: {idx + 1}/{total} ({pct}%)\n"
                            f"Valid: {len(results)} | Invalid: {invalid_count}"
                        )
                    except Exception:
                        pass
                continue

            rbx_user_id = auth.get("id", 0)
            username = auth.get("name", "??")

            owned_badge_ids = await check_user_badges(session, rbx_user_id, badge_ids, proxy)
            owned_badges = [badge_names.get(bid, "??") for bid in owned_badge_ids]

            result = {
                "username": username,
                "user_id": rbx_user_id,
                "cookie": cookie,
                "badges_owned": owned_badges,
                "badges_total": len(badge_ids),
                "gamepasses_available": list(pass_names.values()),
            }
            results.append(result)

            now = time.time()
            if now - last_update[0] >= 3:
                last_update[0] = now
                pct = int((idx + 1) / total * 100)
                try:
                    await status_msg.edit_text(
                        f"**Game Check: {game_name}**\n"
                        f"Progress: {idx + 1}/{total} ({pct}%)\n"
                        f"Valid: {len(results)} | Invalid: {invalid_count}"
                    )
                except Exception:
                    pass

    increment_checks(user_id, valid=len(results), invalid=invalid_count)

    lines = [f"=== Game Check: {game_name} ==="]
    lines.append(f"Total: {total} | Valid: {len(results)} | Invalid: {invalid_count}")
    lines.append(f"Game Badges: {len(badge_ids)} | Game Passes: {len(pass_names)}")
    lines.append("")
    for r in results:
        lines.append(f"{'='*40}")
        lines.append(f"Username: {r['username']}")
        lines.append(f"User ID: {r['user_id']}")
        lines.append(f"Badges Owned: {len(r['badges_owned'])}/{r['badges_total']}")
        if r["badges_owned"]:
            lines.append(f"  Badges: {', '.join(r['badges_owned'][:20])}")
        lines.append(f"Cookie: {r['cookie']}")
        lines.append(f"{'='*40}")
        lines.append("")

    result_path = RESULTS_DIR / f"game_check_{check_id}.txt"
    with open(result_path, "w") as f:
        f.write("\n".join(lines))

    summary = (
        f"**Game Check Complete: {game_name}**\n\n"
        f"Total: {total}\n"
        f"Valid: {len(results)}\n"
        f"Invalid: {invalid_count}\n"
        f"Game Badges: {len(badge_ids)}\n"
        f"Game Passes: {len(pass_names)}"
    )
    await status_msg.edit_text(summary)
    await client.send_document(
        chat_id=message.chat.id,
        document=str(result_path),
        caption=f"Game check results: {game_name} (`{check_id}`)",
    )
