# bot.py
import asyncio
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import Command

# === НАСТРОЙКИ ===
BOT_TOKEN = "8542446282:AAGr6acm4O69_psJZvWn0U4AFeu8w0Ow1kA"
ADMIN_CHAT_ID = 5433714224

bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()

# === СОСТОЯНИЯ ОПРОСА ===
class RepairQuiz(StatesGroup):
    device_type = State()
    model = State()
    issue = State()
    location = State()
    contact_time = State()

# === КНОПКИ ===
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🔧 Заказать выезд")],
        [KeyboardButton(text="📋 Прайс"), KeyboardButton(text="🎁 Акции")],
        [KeyboardButton(text="⭐ Отзывы"), KeyboardButton(text="📞 Связаться")],
    ],
    resize_keyboard=True,
    one_time_keyboard=False
)

device_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📱 Телефон"), KeyboardButton(text="💻 Ноутбук")],
        [KeyboardButton(text="🖥️ Планшет"), KeyboardButton(text="🎧 Другое")],
    ],
    resize_keyboard=True
)

# === ОТЗЫВЫ (можно обновлять в этом списке) ===
REVIEWS = [
    "💬 *Анна, Москва (ЦАО)*:\n«Разбила экран iPhone 13 — приехали за 40 минут! Заменили на месте, дали гарантию. Очень вежливый мастер!»",
    "💬 *Дмитрий, Химки*:\n«Ноутбук не включался после обновления. Revofix спас — починили за час. Цена адекватная, без навязывания услуг.»",
    "💬 *Екатерина, Люберцы*:\n«Попала вода в телефон. Думала — всё потеряно. Мастер забрал, восстановил данные и починил! Спасибо огромное!»"
]

# === ОБРАБОТЧИКИ ===
@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "👋 Привет! Это *Revofix* — выездной ремонт техники в Москве и области.\n\n"
        "Мы приедем к вам в течение часа, починим на месте или заберём в мастерскую.\n"
        "Гарантия до 6 месяцев. Диагностика — бесплатно!",
        reply_markup=main_kb,
        parse_mode="Markdown"
    )

@router.message(F.text == "⭐ Отзывы")
async def show_reviews(message: Message):
    reviews_text = "🌟 *Настоящие отзывы клиентов Revofix:*\n\n" + "\n\n".join(REVIEWS)
    await message.answer(reviews_text, parse_mode="Markdown", reply_markup=main_kb)

@router.message(F.text == "🔧 Заказать выезд")
async def start_quiz(message: Message, state: FSMContext):
    await message.answer("Хорошо! Давайте уточним детали.\n\n1️⃣ Какой гаджет нужно починить?", reply_markup=device_kb)
    await state.set_state(RepairQuiz.device_type)

@router.message(RepairQuiz.device_type)
async def process_device(message: Message, state: FSMContext):
    await state.update_data(device=message.text)
    await message.answer("2️⃣ Укажите модель (например: iPhone 14, Samsung A54, MacBook Air M1):", reply_markup=None)
    await state.set_state(RepairQuiz.model)

@router.message(RepairQuiz.model)
async def process_model(message: Message, state: FSMContext):
    await state.update_data(model=message.text)
    await message.answer("3️⃣ Что случилось? Опишите поломку (например: не включается, разбит экран, попала вода):")
    await state.set_state(RepairQuiz.issue)

@router.message(RepairQuiz.issue)
async def process_issue(message: Message, state: FSMContext):
    await state.update_data(issue=message.text)
    await message.answer("4️⃣ Где вы находитесь? Укажите район Москвы или город области (например: ЦАО, Химки, Люберцы):")
    await state.set_state(RepairQuiz.location)

@router.message(RepairQuiz.location)
async def process_location(message: Message, state: FSMContext):
    await state.update_data(location=message.text)
    await message.answer("5️⃣ Когда удобно связаться? (например: сейчас, сегодня до 18:00, завтра утром):")
    await state.set_state(RepairQuiz.contact_time)

@router.message(RepairQuiz.contact_time)
async def process_contact_time(message: Message, state: FSMContext):
    await state.update_data(contact_time=message.text)
    data = await state.get_data()
    
    summary = (
        f"✅ *Ваша заявка на выезд:*\n\n"
        f"🔹 Устройство: {data['device']}\n"
        f"🔹 Модель: {data['model']}\n"
        f"🔹 Проблема: {data['issue']}\n"
        f"🔹 Адрес: {data['location']}\n"
        f"🔹 Связаться: {data['contact_time']}\n\n"
        f"Мастер свяжется с вами в ближайшее время!"
    )
    
    await message.answer(summary, parse_mode="Markdown", reply_markup=main_kb)
    
    # Отправка админу
    user_info = f"@{message.from_user.username}" if message.from_user.username else f"ID: {message.from_user.id}"
    admin_msg = (
        f"🆕 *Новая заявка на выезд!*\n"
        f"👤 {user_info}\n\n"
        f"{summary}"
    )
    try:
        await bot.send_message(ADMIN_CHAT_ID, admin_msg, parse_mode="Markdown")
    except Exception as e:
        print(f"Ошибка отправки админу: {e}")
    
    await state.clear()

# === ДРУГИЕ КОМАНДЫ ===
@router.message(F.text == "📋 Прайс")
async def show_price(message: Message):
    await message.answer(
        "📱 *Основные цены (выезд в черте МКАД):*\n\n"
        "• Замена экрана — от 1 800 ₽\n"
        "• Замена аккумулятора — от 1 900 ₽\n"
        "• Диагностика — бесплатно\n"
        "• Выезд за МКАД — +300–700 ₽\n\n"
        "💡 Точную цену скажем после диагностики — без скрытых платежей!",
        parse_mode="Markdown",
        reply_markup=main_kb
    )

@router.message(F.text == "🎁 Акции")
async def show_promo(message: Message):
    await message.answer(
        "🔥 *Текущие акции Revofix:*\n\n"
        "1. Первая диагностика — **бесплатно**\n"
        "2. Приведи друга — получи **20% скидку**\n"
        "3. Ремонт до 12:00 — **скидка 10%**\n\n"
        "Актуально до конца месяца!",
        parse_mode="Markdown",
        reply_markup=main_kb
    )

@router.message(F.text == "📞 Связаться")
async def contact_info(message: Message):
    await message.answer(
        "Вы можете:\n"
        "• Написать сюда — мы онлайн с 9:00 до 22:00\n"
        "• Или позвонить: +7 (XXX) XXX-XX-XX\n\n"
        "Но лучше оставить заявку через бота — так быстрее!",
        reply_markup=main_kb
    )

# === ЗАПУСК ===
async def main():
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())