import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# ====================== НАСТРОЙКИ ======================
TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "9262010621"))
# =======================================================

logging.basicConfig(level=logging.INFO)

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

SERVICES = {
    "photo": {
        "name": "📸 Фото-пакет",
        "price": 700,
        "ask": "Кидай фото, которые нужно сделать сексуальными для Авито.\nМожно несколько штук сразу."
    },
    "title_desc": {
        "name": "✍️ Заголовок + Описание",
        "price": 500,
        "ask": "Присылай текущий текст объявления или просто ссылку на него.\nЯ превращу это в оружие продаж."
    },
    "full": {
        "name": "🚀 Полный фарш (фото + текст)",
        "price": 1000,
        "ask": "Присылай всё, что есть:\n• Ссылку на объявление или текст\n• Фотки\n\nЧем больше дашь — тем злее будет результат."
    },
    "scripts": {
        "name": "💬 Скрипты для клиентов",
        "price": 500,
        "ask": "Напиши нишу (что продаёшь) и я сделаю тебе скрипты, от которых люди будут писать сами."
    }
}

class OrderState(StatesGroup):
    waiting_data = State()

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"📸 Фото-пакет — 700 ₽", callback_data="service_photo")],
        [InlineKeyboardButton(text=f"✍️ Заголовок + Описание — 500 ₽", callback_data="service_title_desc")],
        [InlineKeyboardButton(text=f"🚀 Полный фарш — 1000 ₽", callback_data="service_full")],
        [InlineKeyboardButton(text=f"💬 Скрипты — 500 ₽", callback_data="service_scripts")],
        [InlineKeyboardButton(text="👨‍💻 Написать живому человеку", callback_data="contact_manager")]
    ])

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    text = (
        "О, новый желающий прокачать своё объявление!\n\n"
        "Я — <b>SP Design Avito Bot</b>.\n"
        "Моя работа — делать так, чтобы твои объявления не просто висели, а реально продавали.\n\n"
        "Выбирай, что будем улучшать:"
    )
    await message.answer(text, reply_markup=main_menu(), parse_mode="HTML")

@dp.callback_query(F.data == "contact_manager")
async def contact_manager(callback: CallbackQuery):
    await callback.message.answer(
        "Хорошо, живой человек уже в курсе.\n"
        "Напиши сюда что нужно, или просто жди — скоро ответят.\n\n"
        "А пока можешь выбрать услугу кнопками выше 👆"
    )
    # Уведомляем админа
    user = callback.from_user
    await bot.send_message(
        ADMIN_ID,
        f"📩 Человек хочет живого общения\n\n"
        f"Имя: {user.full_name}\n"
        f"Юзернейм: @{user.username if user.username else 'нет'}\n"
        f"ID: <code>{user.id}</code>",
        parse_mode="HTML"
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("service_"))
async def choose_service(callback: CallbackQuery, state: FSMContext):
    service_key = callback.data.replace("service_", "")
    service = SERVICES[service_key]

    await state.update_data(service_key=service_key)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💸 Оплатить {service['price']} ₽", callback_data="pay")],
        [InlineKeyboardButton(text="◀️ Назад в меню", callback_data="back_to_menu")]
    ])

    text = (
        f"<b>{service['name']}</b>\n"
        f"Цена: <b>{service['price']} ₽</b>\n\n"
        f"Жми «Оплатить», и поехали."
    )
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "Ладно, выбирай заново:",
        reply_markup=main_menu()
    )
    await callback.answer()

@dp.callback_query(F.data == "pay")
async def process_pay(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    service_key = data.get("service_key")
    service = SERVICES[service_key]

    await callback.message.edit_text(
        f"💸 <b>Оплата прошла</b> (пока тестовый режим)\n\n"
        f"Услуга: {service['name']}\n"
        f"Сумма: {service['price']} ₽\n\n"
        f"{service['ask']}",
        parse_mode="HTML"
    )
    await state.set_state(OrderState.waiting_data)
    await callback.answer("Оплата принята 👍")

@dp.message(OrderState.waiting_data)
async def receive_order_data(message: Message, state: FSMContext):
    data = await state.get_data()
    service_key = data.get("service_key")
    service = SERVICES[service_key]
    user = message.from_user

    # Собираем информацию о том, что прислал клиент
    content_info = []
    if message.text:
        content_info.append(f"Текст/ссылка:\n{message.text}")
    if message.photo:
        content_info.append(f"Фото: {len(message.photo)} шт.")
    if message.document:
        content_info.append(f"Файл: {message.document.file_name}")

    content_text = "\n\n".join(content_info) if content_info else "Что-то странное прислал"

    admin_text = (
        f"🆕 <b>Новый заказ!</b>\n\n"
        f"Услуга: {service['name']}\n"
        f"Цена: {service['price']} ₽\n\n"
        f"От кого: {user.full_name}\n"
        f"Юзернейм: @{user.username if user.username else 'нет'}\n"
        f"ID: <code>{user.id}</code>\n\n"
        f"<b>Что прислал:</b>\n{content_text}"
    )

    try:
        if message.photo:
            await bot.send_photo(ADMIN_ID, photo=message.photo[-1].file_id, caption=admin_text, parse_mode="HTML")
        elif message.document:
            await bot.send_document(ADMIN_ID, document=message.document.file_id, caption=admin_text, parse_mode="HTML")
        else:
            await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")
    except Exception as e:
        logging.error(f"Ошибка отправки админу: {e}")

    await message.answer(
        "Принято. ✅\n\n"
        "Материалы улетели мастеру.\n"
        "Теперь сиди спокойно и жди, пока твоё объявление станет опасным для конкурентов.\n\n"
        "Если хочешь ещё что-то — жми /start"
    )
    await state.clear()

@dp.message(F.text)
async def handle_links_and_text(message: Message, state: FSMContext):
    # Если человек просто кидает ссылку без выбора услуги
    if "avito.ru" in message.text.lower() or "www.avito" in message.text.lower():
        await message.answer(
            "Вижу ссылку на Авито 👀\n\n"
            "Сначала выбери услугу в меню, а потом кидай ссылку.\n"
            "Или нажми /start"
        )
    else:
        await message.answer("Нажми /start, чтобы начать.")

@dp.message()
async def fallback(message: Message):
    await message.answer("Я понимаю только через /start и кнопки. Давай по порядку 😉")

async def main():
    print("Бот SP Design Avito Bot запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
