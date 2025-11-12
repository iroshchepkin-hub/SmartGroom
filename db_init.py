import asyncpg
import os
from dotenv import load_dotenv
import asyncio

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

async def init_db():
        conn = await asyncpg.connect(DATABASE_URL)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id SERIAL PRIMARY KEY,
                telegram_id BIGINT UNIQUE,
                name TEXT,
                phone TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        await conn.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                 id SERIAL PRIMARY KEY,
                 client_id INTEGER REFERENCES clients(id) ON DELETE CASCADE,
                 service TEXT,
                 date DATE,
                 time TIME,
                 status TEXT DEFAULT 'Запланировано',
                 reminder_sent BOOLEAN DEFAULT FALSE
            );

        """)

        await conn.close()

# async def add_reminder_column():
#     conn = await asyncpg.connect(DATABASE_URL)
#     try:
#         await conn.execute("""
#             ALTER TABLE appointments
#             ADD COLUMN IF NOT EXISTS reminder_sent BOOLEAN DEFAULT FALSE;
#         """)
#         print("Колонка reminder_sent добавлена (или уже существует)")
#     finally:
#         await conn.close()



if __name__ == "__main__":
    asyncio.run(init_db())
