import aiohttp
import asyncpg
from datetime import datetime
import asyncio
from aiogram import Bot

async def check_reminder(bot: Bot, DATABASE_URL: str):
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        now = datetime.now()
        rows = await conn.fetch("""SELECT a.id, c.telegram_id, a.service, a.date, a.time 
                                  FROM appointments a
                                  JOIN clients c ON a.client_id = c.id
                                  WHERE a.reminder_sent = FALSE
                              """)
        for row in rows:
            appointment_dt = datetime.combine(row["date"], row["time"])
            if 0<(appointment_dt-now).total_seconds() <= 3600:
                appointment_time = row['time'].strftime("%H:%M")
                await bot.send_message( row['telegram_id'],
    f"⏰ Напоминание: ваша запись на услугу {row['service']} в {appointment_time}!")
                await conn.execute("""UPDATE appointments SET reminder_sent = true WHERE id = $1;""",row['id'])
    finally:
        await conn.close()

async def reminder_task(bot: Bot, DATABASE_URL: str):
    while True:
        try:
            await check_reminder(bot, DATABASE_URL)

        except Exception as e:
            print("Failed to reminder:", e)

        await asyncio.sleep(60)

