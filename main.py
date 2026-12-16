import asyncio
import random
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

# ==================== НАСТРОЙКИ ====================
TOKEN = "8850808552:AAGOQya690HHxWnrz80a45pYGTLFDqr9FlA"
DICE_EMOJI = "🎲"

# Состояние игр и статистика
games = {}
stats = {}

# ==================== УТИЛИТЫ ====================
def get_theme_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌙 Темная тема", callback_data="theme_dark"),
         InlineKeyboardButton(text="☀️ Светлая тема", callback_data="theme_light")]
    ])

def get_continue_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Продолжить дуэль", callback_data="continue"),
         InlineKeyboardButton(text="📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton(text="❌ Закончить", callback_data="stop")]
    ])

def get_start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Начать дуэль", callback_data="start_game")]
    ])

def get_user_game(user_id):
    return games.get(user_id)

def init_game(user_id):
    games[user_id] = {
        "turn": "user",
        "round": 1,
        "user_score": 0,
        "bot_score": 0,
        "user_rolls": 0,
        "bot_rolls": 0
    }

def update_stats(user_id, result):
    if user_id not in stats:
        stats[user_id] = {"wins": 0, "losses": 0, "draws": 0}
    if result == "win":
        stats[user_id]["wins"] += 1
    elif result == "loss":
        stats[user_id]["losses"] += 1
    else:
        stats[user_id]["draws"] += 1

# ==================== ОБРАБОТЧИКИ ====================
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: Message):
    games[message.from_user.id] = {"theme": "light"}
    await message.answer(
        "👋 **Привет!**\n"
        "Добро пожаловать в **Дуэль в кости**!\n\n"
        "Перед началом игры выберите тему интерфейса:",
        reply_markup=get_theme_keyboard()
    )

@dp.callback_query(F.data.in_["theme_dark", "theme_light"])
async def choose_theme(callback: CallbackQuery):
    theme = "dark" if callback.data == "theme_dark" else "light"
    games[callback.from_user.id]["theme"] = theme
    emoji = "🌙" if theme == "dark" else "☀️"
    await callback.message.edit_text(
        f"{emoji} Тема **{theme}** выбрана!\n\n"
        "Теперь вы готовы к дуэли?\n"
        "Каждый из вас бросает **2 кубика** по очереди.\n"
        "Игра состоит из **3 раундов**.\n"
        "У кого больше очков — тот победитель!",
        reply_markup=get_start_keyboard()
    )
    await callback.answer()

@dp.callback_query(F.data == "start_game")
async def start_duel(callback: CallbackQuery):
    user_id = callback.from_user.id
    init_game(user_id)
    await callback.message.edit_text(
        "⚔️ **Дуэль началась!**\n\n"
        "Раунд 1/3\n"
        "🎯 Ваш ход — бросьте кубики!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎲 Бросить кубики", callback_data="user_roll")]
        ])
    )
    await callback.answer()

@dp.callback_query(F.data == "user_roll")
async def user_roll(callback: CallbackQuery):
    user_id = callback.from_user.id
    game = get_user_game(user_id)
    if not game or game["turn"] != "user":
        await callback.answer("Сейчас не ваш ход!", show_alert=True)
        return

    # Анимация броска
    await callback.message.chat.send_dice(DICE_EMOJI)
    await asyncio.sleep(1.5)

    # Бросаем 2 кубика
    dice1 = random.randint(1, 6)
    dice2 = random.randint(1, 6)
    user_sum = dice1 + dice2
    game["user_score"] += user_sum
    game["user_rolls"] += 1

    # Проверяем, закончился ли раунд
    if game["user_rolls"] >= 2:
        game["turn"] = "bot"
        await callback.message.edit_text(
            f"🎲 Вы бросили: {dice1} + {dice2} = **{user_sum}**\n"
            f"Ваш счёт: {game['user_score']}\n\n"
            "🤖 Ход бота...",
            reply_markup=None
        )
        await bot_action(callback.message.chat, user_id)
    else:
        await callback.message.edit_text(
            f"🎲 Вы бросили: {dice1} + {dice2} = **{user_sum}**\n"
            f"Ваш счёт: {game['user_score']}\n"
            f"Осталось бросков: {2 - game['user_rolls']}\n\n"
            "🎯 Бросьте ещё раз!",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎲 Бросить кубики", callback_data="user_roll")]
            ])
        )
    await callback.answer()

async def bot_action(chat, user_id):
    game = get_user_game(user_id)
    for i in range(2):
        await chat.send_dice(DICE_EMOJI)
        await asyncio.sleep(1.5)
        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)
        bot_sum = dice1 + dice2
        game["bot_score"] += bot_sum
        game["bot_rolls"] += 1
        await chat.send_text(f"🤖 Бот бросил: {dice1} + {dice2} = **{bot_sum}**")
        await asyncio.sleep(1)

    # Конец раунда
    game["round"] += 1
    if game["round"] > 3:
        await end_duel(chat, user_id)
    else:
        game["turn"] = "user"
        game["user_rolls"] = 0
        game["bot_rolls"] = 0
        await chat.send_text(
            f"📊 Счёт после раунда {game['round'] - 1}:\n"
            f"Вы: {game['user_score']} | Бот: {game['bot_score']}\n\n"
            f"Раунд {game['round']}/3\n"
            "🎯 Ваш ход!",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🎲 Бросить кубики", callback_data="user_roll")]
            ])
        )

async def end_duel(chat, user_id):
    game = get_user_game(user_id)
    user_score = game["user_score"]
    bot_score = game["bot_score"]

    if user_score > bot_score:
        result = "🏆 **ВЫ ПОБЕДИЛИ!**"
        update_stats(user_id, "win")
    elif bot_score > user_score:
        result = "🤖 **ПОБЕДИЛ БОТ!**"
        update_stats(user_id, "loss")
    else:
        result = "🤝 **НИЧЬЯ!**"
        update_stats(user_id, "draw")

    await chat.send_text(
        f"⚔️ **Дуэль окончена!**\n\n"
        f"Итоговый счёт:\n"
        f"Вы: {user_score} | Бот: {bot_score}\n\n"
        f"{result}",
        reply_markup=get_continue_keyboard()
    )
    del games[user_id]

@dp.callback_query(F.data == "continue")
async def continue_game(callback: CallbackQuery):
    user_id = callback.from_user.id
    init_game(user_id)
    await callback.message.edit_text(
        "⚔️ **Новая дуэль!**\n\n"
        "Раунд 1/3\n"
        "🎯 Ваш ход — бросьте кубики!",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎲 Бросить кубики", callback_data="user_roll")]
        ])
    )
    await callback.answer()

@dp.callback_query(F.data == "stats")
async def show_stats(callback: CallbackQuery):
    user_id = callback.from_user.id
    user_stats = stats.get(user_id, {"wins": 0, "losses": 0, "draws": 0})
    total = user_stats["wins"] + user_stats["losses"] + user_stats["draws"]
    
    if total == 0:
        await callback.message.edit_text(
            "📊 **Ваша статистика:**\n\n"
            "Вы еще не играли в дуэли!\n"
            "Нажмите «Начать дуэль», чтобы сыграть первую игру.",
            reply_markup=get_start_keyboard()
        )
    else:
        win_rate = round(user_stats["wins"] / total * 100)
        await callback.message.edit_text(
            "📊 **Ваша статистика:**\n\n"
            f"🏆 Побед: {user_stats['wins']}\n"
            f"🤖 Поражений: {user_stats['losses']}\n"
            f"🤝 Ничьих: {user_stats['draws']}\n"
            f"📈 Процент побед: {win_rate}%\n\n"
            "Хотите продолжить?",
            reply_markup=get_continue_keyboard()
        )
    await callback.answer()

@dp.callback_query(F.data == "stop")
async def stop_game(callback: CallbackQuery):
    user_id = callback.from_user.id
    if user_id in games:
        del games[user_id]
    await callback.message.edit_text(
        "👋 Игра окончена. Спасибо за игру!\n"
        "Напишите /start, чтобы начать заново."
    )
    await callback.answer()

# ==================== АВТО-ПИНГ (чтобы не засыпал) ====================
async def keep_alive(bot: Bot):
    """Отправляет пинг каждые 4 минуты, чтобы хостинг не останавливал бота"""
    while True:
        await asyncio.sleep(240)  # 4 минуты
        try:
            await bot.get_me()
        except Exception:
            pass

# ==================== ЗАПУСК ====================
async def main():
    bot = Bot(token=TOKEN)
    
    # Запускаем авто-пинг
    asyncio.create_task(keep_alive(bot))
    
    # Запускаем бота
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
