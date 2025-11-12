
import asyncpg
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from dotenv import load_dotenv
import asyncio
import os
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import db
from datetime import datetime
from db import DATABASE_URL
from reminders import reminder_task
from admin_module import admin_router


load_dotenv()
TOKEN = os.getenv('BOT_TOKEN')
bot = Bot(TOKEN)
dp = Dispatcher()





class BookAppointment(StatesGroup):
    waiting_for_service = State()
    waiting_for_datetime = State()

class RegistrationClient(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()
# Команда /start
@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text ='Записаться', callback_data='book_appointment' )]
    ]
    )
    telegram_id = message.from_user.id
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        user_exist = await conn.fetchval('''SELECT id FROM clients WHERE telegram_id = $1''', telegram_id)
        if not user_exist:
            await message.answer('Привет! Похоже ты тут впервые, давай зарегистрируемся! Как тебя зовут?')
            await state.set_state(RegistrationClient.waiting_for_name)
        else:
            await message.answer("С возвращением!",reply_markup=keyboard)
    finally:
        await conn.close()

@dp.message(RegistrationClient.waiting_for_name)
async def get_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer('Отлично! Теперь отправь свой номер телефона 📞')
    await state.set_state(RegistrationClient.waiting_for_phone)

@dp.message(RegistrationClient.waiting_for_phone)
async def get_date(message: types.Message, state: FSMContext):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
        [InlineKeyboardButton(text='Записаться', callback_data='book_appointment')]
         ])
    user_data = await state.get_data()
    telegram_id =message.from_user.id
    name = user_data['name']
    phone = message.text

    client_id = await db.add_client(telegram_id, name, phone)
    await message.answer(f"Готово, {name}! ✅ Вы зарегистрированы.\nТеперь вы можете записаться на услугу.",reply_markup=keyboard)
    await state.clear()

@dp.callback_query(lambda c: c.data == 'book_appointment')
async def book_appointment(call: types.CallbackQuery, state: FSMContext):
    service_keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✂️ Стрижка", callback_data="service_Стрижка")],
            [InlineKeyboardButton(text="🛁 Купание", callback_data="service_Купание")],
            [InlineKeyboardButton(text="🐾 Маникюр", callback_data="service_Маникюр")]
        ]
    )
    await call.message.answer('Выберите услугу:', reply_markup=service_keyboard)
    await state.set_state(BookAppointment.waiting_for_service)

@dp.callback_query(lambda c: c.data.startswith("service_"))
async def choose_service(callback_query: types.CallbackQuery, state: FSMContext):
    service = callback_query.data.replace("service_", "")
    await state.update_data(service=service)

    await callback_query.message.answer(
        "Введите дату и время записи в формате:\n📅 <b>ГГГГ-ММ-ДД ЧЧ:ММ</b>\n\nНапример: <code>2025-11-09 14:30</code>",
        parse_mode="HTML"
    )
    await state.set_state(BookAppointment.waiting_for_datetime)

@dp.message(BookAppointment.waiting_for_datetime)
async def get_datetime(message: types.Message, state: FSMContext):
    user_data = await state.get_data()

    service = user_data['service']
    SERVICE_NAMES = {
        "haircut": "Стрижка",
        "bath": "Купание",
        "manicure": "Маникюр"
    }
    service_name = SERVICE_NAMES.get(service, service)
    try:
        # Преобразуем строку в datetime
        dt = datetime.strptime(message.text.strip(), "%Y-%m-%d %H:%M")
        date_ = dt.date()
        time_ = dt.time()
    except ValueError:
        await message.answer("❌ Неверный формат! Попробуй снова в виде: 2025-11-09 14:30")
        return

    processing_message = await message.answer("⏳ Обрабатываю вашу запись...")

        # Проверяем, не занято ли это время
    available = await db.is_time_available(date_, time_)
    if not available:
        await processing_message.edit_text("😔 Это время уже занято. Попробуй выбрать другое ⏰")
        return

    telegram_id = message.from_user.id
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        client_id = await conn.fetchval("SELECT id FROM clients WHERE telegram_id = $1", telegram_id)
        if not client_id:
            await message.answer("❌ Ошибка: не найден клиент. Попробуй перезапустить командой /start")
            return

    finally:
        await conn.close()

    # Добавляем запис]vf..ь
    appointment_id = await db.add_appointment(client_id, service, date_, time_)

    await processing_message.edit_text(
        f"✅ Отлично! Вы записаны на услугу <b>{service_name}</b>\n📅 {date_} ⏰ {time_}",
        parse_mode="HTML"
    )
    await state.clear()

# отмена записи клиентом
@dp.message(Command("my_appointments"))
async def my_appointments(message: types.Message):
    telegram_id = message.from_user.id
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        client_id = await conn.fetchval("SELECT id FROM clients WHERE telegram_id = $1", telegram_id)
        if not client_id:
            await message.answer('❌ Клиент не найден. Сначала зарегистрируйтесь командой /start')
            return
        appointments = await db.get_appointments_by_client(client_id)
        if not appointments:
            await message.answer('У вас пока нет записей')
            return
        buttons = []
        for app in appointments:
            if app['status'] != 'Отменена' and app['status'] != 'Оказана':
                buttons.append([  # ОБЕРНУТО В СПИСОК
                    InlineKeyboardButton(
                        text=f"{app['service']} {app['date']} {app['time']}",
                        callback_data=f"cancel_{app['id']}"
                    )
                ])

        keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

        await message.answer("Ваши записи. Для отмены нажмите на соответсвующую запись", reply_markup=keyboard)
    finally:
        await conn.close()
@dp.callback_query(lambda c: c.data.startswith("cancel_"))
async def cancel_appointment(call: types.CallbackQuery):
    appointment_id =int(call.data.replace("cancel_", ""))
    await db.cancel_appointment(appointment_id)

    keyboard = call.message.reply_markup
    if keyboard:
        # новый список кнопок без нажатой
        new_buttons = [
            row for row in keyboard.inline_keyboard
            if all(btn.callback_data != f"cancel_{appointment_id}" for btn in row)
        ]
        new_keyboard = InlineKeyboardMarkup(inline_keyboard=new_buttons)

        # Обновляем клавиатуру в сообщении
        await call.message.edit_reply_markup(reply_markup=new_keyboard)














async def main():
    asyncio.create_task(reminder_task(bot, os.getenv("DATABASE_URL")))
    dp.include_router(admin_router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())



