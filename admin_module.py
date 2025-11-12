
import asyncpg
from aiogram import types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from dotenv import load_dotenv
import os
from aiogram import Router, types, F

from db import DATABASE_URL

load_dotenv()
ADMINS = [int(x) for x in os.getenv("ADMINS","").split(",") if x.strip()]

admin_router = Router()


class AdminPanel(StatesGroup):
    waiting_for_phone = State()



@admin_router.message(Command('admin'))
async def admin_start(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMINS:
        await message.answer('❌ У вас нет доступа к админ-панели.')
        return

    await message.answer('Введите телефон клиента (в том виде как в базе):')
    await state.set_state(AdminPanel.waiting_for_phone)

@admin_router.message(AdminPanel.waiting_for_phone)
async def show_appointments(message: types.Message, state: FSMContext):
    phone = message.text
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        client =  await conn.fetchrow("SELECT id, name FROM clients WHERE phone = $1", phone)
        if not client:
            await message.answer('Клиент не найден')
            await state.clear()
            return
        appointments = await conn.fetch(
            "SELECT id, service, date, time, status "
            "FROM appointments WHERE client_id = $1 and status = $2",
            client['id'], "Запланировано")

        if not appointments:
            await message.answer("Нету запланированных записей")
            await state.clear()
            return

        for app in appointments:
            text = f"🆔 {app['id']} — {app['service']}\n📅 {app['date']} ⏰ {app['time']}\nСтатус: {app['status']}"

            # Кнопки для смены статуса
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Оказана", callback_data=f"set_status_{app['id']}_Оказана"),
                    InlineKeyboardButton(text="❌ Отменена", callback_data=f"set_status_{app['id']}_Отменена")
                ],

            ])

            await message.answer(text, reply_markup=keyboard)

    finally:
        await conn.close()
        await state.clear()

@admin_router.callback_query(lambda c: c.data.startswith("set_status_"))
async def set_status(call: types.CallbackQuery):
    _,_,app_id_str,new_status = call.data.split("_", 3)
    app_id = int(app_id_str)

    await call.message.edit_text(new_status)
    await call.answer()
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        await conn.execute(
            "UPDATE appointments SET status = $1 WHERE id = $2", new_status, app_id)

    finally :
        await conn.close()




