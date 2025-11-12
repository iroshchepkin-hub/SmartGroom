import aiohttp
import asyncpg
import os
from dotenv import load_dotenv
import asyncio
from datetime import date, time

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

async def add_client(telegram_id: int, name: str, phone: str):
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        query = """
        INSERT INTO clients (telegram_id, name, phone) VALUES ($1, $2, $3)
        RETURNING id;
        """
        client_id = await conn.fetchval(query, telegram_id, name, phone)
        print(f"Клиент добавлен с ID {client_id}")
        return client_id
    finally:
        await conn.close()


# Функция добавления записи теперь использует client_id
async def add_appointment(client_id: int, service: str, date, time, status: str = 'Запланировано'):
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        query = """
        INSERT INTO appointments (client_id, service, date, time, status)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id;
        """
        appointment_id = await conn.fetchval(query, client_id, service, date, time, status)
        return appointment_id
    finally:
        await conn.close()


# Получение записей по клиенту
async def get_appointments_by_client(client_id: int):
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        query = """
        SELECT id, service, date, time, status
        FROM appointments
        WHERE client_id = $1
        ORDER BY date, time;
        """
        appointments = await conn.fetch(query, client_id)
        return [
            {"id": a["id"], "service": a["service"], "date": a["date"], "time": a["time"], "status": a["status"]}
            for a in appointments
        ]
    finally:
        await conn.close()




async def cancel_appointment(appointment_id: int):
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        query = """
        
        UPDATE appointments
        SET status = 'Отменена'
        WHERE id = $1
        RETURNING id;
        """
        result = await conn.fetchval(query, appointment_id)
        if result:
            print(f'Запись с ID {appointment_id} отменена')
            return True
        else:
            print(f'Запись с ID {appointment_id} не найдена')
            return False
    finally:
        await conn.close()


from datetime import date, time

async def is_time_available(date_: date, time_: time) -> bool:
    """
    Проверяет, занято ли время у любого питомца.
    Возвращает True, если свободно, False — если занято.
    """
    conn = await asyncpg.connect(DATABASE_URL)
    try:
        query = """
        SELECT COUNT(*) FROM appointments
        WHERE date = $1 AND time = $2
        """
        count = await conn.fetchval(query, date_, time_)
        return count == 0
    finally:
        await conn.close()








        

