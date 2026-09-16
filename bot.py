import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

import db
from config import BOT_TOKEN, GROUP_CHAT_ID, ROOMS
from messages import format_conflict_message, format_list_item, format_reservation_message
from parsing import ParseError, combine, parse_date, parse_headcount, parse_time_range

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

(
    REQUESTER,
    PHONE,
    HEADCOUNT,
    ROOM,
    DATE,
    TIME,
    PURPOSE,
    NOTE,
    CONFIRM,
) = range(9)

CANCEL_WORDS = {"취소", "그만", "/cancel"}


def _cancel_keyboard_hint() -> str:
    return "\n\n(예약을 그만두려면 '취소' 라고 입력하세요.)"


async def _maybe_cancel(update: Update, text: str) -> bool:
    if text.strip() in CANCEL_WORDS:
        await update.message.reply_text("예약 작성을 취소했습니다.")
        return True
    return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "회의실 예약 봇입니다.\n\n"
        "/예약 - 새 회의실 예약하기\n"
        "/목록 - 예정된 예약 목록 보기 (예: /목록 9.18)\n"
        "/예약취소 <번호> - 예약 취소하기"
    )


async def book_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "신청인(이름 또는 팀명)을 입력해 주세요." + _cancel_keyboard_hint()
    )
    return REQUESTER


async def book_requester(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text
    if await _maybe_cancel(update, text):
        return ConversationHandler.END
    context.user_data["requester"] = text.strip()
    await update.message.reply_text("연락처를 입력해 주세요. (예: 010-1234-5678)")
    return PHONE


async def book_phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text
    if await _maybe_cancel(update, text):
        return ConversationHandler.END
    context.user_data["phone"] = text.strip()
    await update.message.reply_text("사용 인원을 입력해 주세요. (예: 4)")
    return HEADCOUNT


async def book_headcount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text
    if await _maybe_cancel(update, text):
        return ConversationHandler.END
    try:
        context.user_data["headcount"] = parse_headcount(text)
    except ParseError as exc:
        await update.message.reply_text(str(exc))
        return HEADCOUNT

    keyboard = [[InlineKeyboardButton(room, callback_data=room)] for room in ROOMS]
    await update.message.reply_text(
        "사용 장소를 선택해 주세요.", reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ROOM


async def book_room(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data["room"] = query.data
    await query.edit_message_text(f"사용 장소: {query.data}")
    await query.message.reply_text(
        "사용 날짜를 입력해 주세요. (예: 9/18, 9.18, 2026-09-18)"
    )
    return DATE


async def book_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text
    if await _maybe_cancel(update, text):
        return ConversationHandler.END
    try:
        context.user_data["date"] = parse_date(text)
    except ParseError as exc:
        await update.message.reply_text(str(exc))
        return DATE
    await update.message.reply_text(
        "사용 시간을 입력해 주세요. (예: 10:30-12:00, 15:50~17:40)"
    )
    return TIME


async def book_time(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text
    if await _maybe_cancel(update, text):
        return ConversationHandler.END
    try:
        start_time, end_time = parse_time_range(text)
        start_dt, end_dt = combine(context.user_data["date"], start_time, end_time)
    except ParseError as exc:
        await update.message.reply_text(str(exc))
        return TIME

    conflicts = db.find_conflicts(context.user_data["room"], start_dt, end_dt)
    if conflicts:
        await update.message.reply_text(
            format_conflict_message(context.user_data["room"], conflicts)
        )
        return TIME

    context.user_data["start_dt"] = start_dt
    context.user_data["end_dt"] = end_dt
    await update.message.reply_text("사용 내용(용도)을 입력해 주세요.")
    return PURPOSE


async def book_purpose(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text
    if await _maybe_cancel(update, text):
        return ConversationHandler.END
    context.user_data["purpose"] = text.strip()
    await update.message.reply_text(
        "요청사항이 있으면 입력해 주세요. 없으면 '-' 라고 입력하세요."
    )
    return NOTE


async def book_note(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text
    if await _maybe_cancel(update, text):
        return ConversationHandler.END
    note = text.strip()
    context.user_data["note"] = "" if note == "-" else note

    preview = format_reservation_message(
        requester=context.user_data["requester"],
        phone=context.user_data["phone"],
        headcount=context.user_data["headcount"],
        start_dt=context.user_data["start_dt"],
        end_dt=context.user_data["end_dt"],
        room=context.user_data["room"],
        purpose=context.user_data["purpose"],
        note=context.user_data["note"],
    )
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ 예약 확정", callback_data="confirm"),
                InlineKeyboardButton("❌ 취소", callback_data="abort"),
            ]
        ]
    )
    await update.message.reply_text(
        f"아래 내용으로 예약할까요?\n\n{preview}", reply_markup=keyboard
    )
    return CONFIRM


async def book_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    if query.data == "abort":
        await query.edit_message_text("예약 작성을 취소했습니다.")
        return ConversationHandler.END

    data = context.user_data
    conflicts = db.find_conflicts(data["room"], data["start_dt"], data["end_dt"])
    if conflicts:
        await query.edit_message_text(
            format_conflict_message(data["room"], conflicts)
        )
        return ConversationHandler.END

    res_id = db.create_reservation(
        requester=data["requester"],
        phone=data["phone"],
        headcount=data["headcount"],
        room=data["room"],
        start_dt=data["start_dt"],
        end_dt=data["end_dt"],
        purpose=data["purpose"],
        note=data["note"],
        created_by=query.from_user.id,
    )

    text = format_reservation_message(
        requester=data["requester"],
        phone=data["phone"],
        headcount=data["headcount"],
        start_dt=data["start_dt"],
        end_dt=data["end_dt"],
        room=data["room"],
        purpose=data["purpose"],
        note=data["note"],
    )

    await query.edit_message_text(f"✅ 예약이 완료되었습니다. (번호 #{res_id})")

    target_chat = GROUP_CHAT_ID or query.message.chat_id
    await context.bot.send_message(chat_id=target_chat, text=text)
    return ConversationHandler.END


async def book_cancel_conv(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("예약 작성을 취소했습니다.")
    return ConversationHandler.END


async def list_reservations(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    on_date = None
    if context.args:
        try:
            on_date = parse_date(" ".join(context.args))
        except ParseError as exc:
            await update.message.reply_text(str(exc))
            return

    rows = db.list_upcoming(on_date=on_date)
    if not rows:
        await update.message.reply_text("예정된 예약이 없습니다.")
        return

    text = "\n\n".join(format_list_item(row) for row in rows)
    await update.message.reply_text(f"📋 예정된 예약 목록\n\n{text}")


async def cancel_reservation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await update.message.reply_text("사용법: /예약취소 <번호>  (예: /예약취소 12)")
        return
    try:
        res_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("예약 번호는 숫자로 입력해 주세요.")
        return

    row = db.get_reservation(res_id)
    if not row:
        await update.message.reply_text(f"#{res_id} 예약을 찾을 수 없습니다.")
        return

    db.delete_reservation(res_id)
    await update.message.reply_text(
        f"🗑️ #{res_id} 예약이 취소되었습니다. ({row['room']} / {row['requester']})"
    )

    target_chat = GROUP_CHAT_ID or update.message.chat_id
    await context.bot.send_message(
        chat_id=target_chat,
        text=(
            f"❌ 예약이 취소되었습니다.\n"
            f"장소: {row['room']}\n"
            f"신청인: {row['requester']}\n"
            f"내용: {row['purpose']}"
        ),
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled exception", exc_info=context.error)


def build_application() -> Application:
    if not BOT_TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN이 설정되어 있지 않습니다. .env 파일을 확인해 주세요."
        )

    db.init_db()

    application = Application.builder().token(BOT_TOKEN).build()

    booking_conv = ConversationHandler(
        entry_points=[CommandHandler("예약", book_start)],
        states={
            REQUESTER: [MessageHandler(filters.TEXT & ~filters.COMMAND, book_requester)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, book_phone)],
            HEADCOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, book_headcount)],
            ROOM: [CallbackQueryHandler(book_room)],
            DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, book_date)],
            TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, book_time)],
            PURPOSE: [MessageHandler(filters.TEXT & ~filters.COMMAND, book_purpose)],
            NOTE: [MessageHandler(filters.TEXT & ~filters.COMMAND, book_note)],
            CONFIRM: [CallbackQueryHandler(book_confirm)],
        },
        fallbacks=[CommandHandler("cancel", book_cancel_conv)],
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(booking_conv)
    application.add_handler(CommandHandler("목록", list_reservations))
    application.add_handler(CommandHandler("예약취소", cancel_reservation))
    application.add_error_handler(error_handler)

    return application


def main() -> None:
    application = build_application()
    logger.info("회의실 예약 봇을 시작합니다.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
