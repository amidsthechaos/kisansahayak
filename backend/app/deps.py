# backend/app/deps.py
from app.config import settings
from app.db import get_db

async def get_settings():
    return settings

async def get_database():
    return await get_db()
