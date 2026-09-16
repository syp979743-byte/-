import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
GROUP_CHAT_ID = os.getenv("TELEGRAM_GROUP_CHAT_ID", "")
COMPANY_NAME = os.getenv("COMPANY_NAME", "시즌글라스")
DB_PATH = os.getenv("DB_PATH", "reservations.db")

ROOMS = [
    room.strip()
    for room in os.getenv("MEETING_ROOMS", "A동 회의실,B동 회의실").split(",")
    if room.strip()
]
