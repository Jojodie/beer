from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ConversationHandler, CallbackQueryHandler, MessageHandler, filters, CallbackContext

import os
TOKEN = os.environ.get('BOT_TOKEN')

ASK_PIVO_CUPS, ASK_GLASSES = range(2)

async def start(update: Update, context: CallbackContext):
    """Показывает главное меню с кнопками."""
    welcome_message = (
        "🎉 Добро пожаловать в бот для расчета правильного открытия донатного бара! 🍻\n\n"
        "Здесь ты всегда сможешь точно узнать, сколько напитков тебе нужно открыть в этом месяце, "
        "учитывая количество пивных кружек и бокалов. 🚀\n\n"
        "Нажми на одну из кнопок ниже, чтобы продолжить."
    )
    keyboard = [
        [InlineKeyboardButton("Перейти к расчету", callback_data='start_calculate')],
        [InlineKeyboardButton("Почитать гайд", callback_data='guide')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.message:
        await update.message.reply_text(welcome_message, reply_markup=reply_markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(welcome_message, reply_markup=reply_markup)
    return ConversationHandler.END

async def handle_guide(update: Update, context: CallbackContext):
    """Отправляет ссылку на гайд."""
    query = update.callback_query
    await query.answer()
    await query.message.reply_text(
        "📚 Вот ссылка на гайд: https://example.com/guide\n\n"
        "Чтобы начать расчёт, нажми /start или используй кнопку «Рассчитать снова»."
    )

async def handle_calculate(update: Update, context: CallbackContext):
    """Начинает опрос: запрашивает количество пивных кружек."""
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("Сколько у вас обычных пивных кружек? (введите целое число)")
    return ASK_PIVO_CUPS

async def ask_pivo_cups(update: Update, context: CallbackContext):
    """Получает количество пивных кружек и запрашивает количество бокалов."""
    text = update.message.text.strip()
    if not text.lstrip('-').isdigit():
        await update.message.reply_text("Пожалуйста, введите целое число!")
        return ASK_PIVO_CUPS

    pivo_cups = int(text)
    if pivo_cups < 0:
        await update.message.reply_text("Количество не может быть отрицательным. Попробуйте ещё раз.")
        return ASK_PIVO_CUPS

    context.user_data['pivo_cups'] = pivo_cups
    await update.message.reply_text("Сколько у вас бокалов? (введите целое число)")
    return ASK_GLASSES

async def ask_glasses(update: Update, context: CallbackContext):
    """Получает количество бокалов, выполняет расчёт и выводит результат с кнопками."""
    text = update.message.text.strip()
    if not text.lstrip('-').isdigit():
        await update.message.reply_text("Пожалуйста, введите целое число!")
        return ASK_GLASSES

    glasses = int(text)
    if glasses < 0:
        await update.message.reply_text("Количество не может быть отрицательным. Попробуйте ещё раз.")
        return ASK_GLASSES

    pivo_cups = context.user_data.get('pivo_cups', 0)
    # Расчёт (оригинальная логика)
    if pivo_cups > 120:
        pivo_cups = 120
    glasses_from_cups = pivo_cups // 3
    total_glasses = glasses + glasses_from_cups

    # Определяем результат по трём категориям
    if total_glasses >= 52:
        result = "В этом месяце открывай 65 + 5 = 70 🍻"
    elif total_glasses < 15:
        result = "В этом месяце открывай только 5 бесплатных (копи кружки)"
    else:
        result = "В этом месяце открывай 15 + 5 = 20 🍻"

    # Кнопки для повторного расчёта и перехода к гайду
    keyboard = [
        [InlineKeyboardButton("🔄 Рассчитать снова", callback_data='restart')],
        [InlineKeyboardButton("📚 Почитать гайд", callback_data='guide')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(f"{result}\n\nХочешь попробовать ещё раз?", reply_markup=reply_markup)
    return ConversationHandler.END

async def cancel(update: Update, context: CallbackContext):
    """Отменяет текущий диалог."""
    await update.message.reply_text("Диалог отменён. Чтобы начать заново, нажми /start")
    return ConversationHandler.END

def main():
    application = Application.builder().token(TOKEN).build()

    # Отдельный обработчик для кнопки "Почитать гайд" (работает всегда)
    application.add_handler(CallbackQueryHandler(handle_guide, pattern='^guide$'))

    # ConversationHandler для сбора данных (активируется через кнопки start_calculate и restart)
    conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(handle_calculate, pattern='^(start_calculate|restart)$')
        ],
        states={
            ASK_PIVO_CUPS: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_pivo_cups)],
            ASK_GLASSES: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_glasses)],
        },
        fallbacks=[
            CommandHandler('cancel', cancel),
            CommandHandler('start', start),   # /start во время диалога — показывает меню и завершает диалог
        ],
    )
    application.add_handler(conv_handler)

    # Обработчик команды /start вне диалога
    application.add_handler(CommandHandler('start', start))

    application.run_polling()

if __name__ == '__main__':
    main()