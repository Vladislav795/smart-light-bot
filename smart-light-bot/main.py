import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import aiomqtt
from dotenv import load_dotenv
import os
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

load_dotenv()

# ================== НАЛАШТУВАННЯ ==================
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

USE_MQTT = True
MQTT_BROKER = "broker.hivemq.com"      # або 
MQTT_PORT = 1883

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ================== Клавіатури ==================
def admin_keyboard():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="Увімкнути все"), KeyboardButton(text="Вимкнути все")],
        [KeyboardButton(text="Зона 1 ON"), KeyboardButton(text="Зона 1 OFF")],
        [KeyboardButton(text="Зона 2 ON"), KeyboardButton(text="Зона 2 OFF")],
        [KeyboardButton(text="Авто режим"), KeyboardButton(text="Статус")],
        [KeyboardButton(text="Скарги")]
    ], resize_keyboard=True)

def user_keyboard():
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="Подати скаргу")],
        [KeyboardButton(text="Статус освітлення")]
    ], resize_keyboard=True)

class ComplaintState(StatesGroup):
    waiting_text = State()

# ================== MQTT ФУНКЦІЇ ==================
async def send_mqtt_command(topic: str, payload: str):
    if not USE_MQTT:
        await bot.send_message(ADMIN_ID, f"📤 Тест: {payload} на {topic}")
        return
    try:
        async with aiomqtt.Client(hostname=MQTT_BROKER, port=MQTT_PORT) as client:
            await client.publish(topic, payload)
            print(f"✅ Відправлено: {topic} = {payload}")
    except Exception as e:
        print(f"❌ MQTT помилка: {e}")

# ================== Хендлери ==================
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    if message.chat.id == ADMIN_ID:
        await message.answer("👑 Ви — Адміністратор", reply_markup=admin_keyboard())
    else:
        await message.answer("👋 Ви — Користувач", reply_markup=user_keyboard())

# === КОМАНДИ КЕРУВАННЯ ===
@dp.message(F.text == "Увімкнути все")
async def turn_all_on(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/all", "ON")
    await message.answer("✅ Увімкнути все → відправлено")

@dp.message(F.text == "Вимкнути все")
async def turn_all_off(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/all", "OFF")
    await message.answer("✅ Вимкнути все → відправлено")

@dp.message(F.text == "Зона 1 ON")
async def zone1_on(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/zone1", "ON")
    await message.answer("✅ Зона 1 Увімкнена → відправлено")

@dp.message(F.text == "Зона 1 OFF")
async def zone1_off(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/zone1", "OFF")
    await message.answer("✅ Зона 1 Вимкнена → відправлено")

@dp.message(F.text == "Зона 2 ON")
async def zone2_on(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/zone2", "ON")
    await message.answer("✅ Зона 2 Увімкнена → відправлено")

@dp.message(F.text == "Зона 2 OFF")
async def zone2_off(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/zone2", "OFF")
    await message.answer("✅ Зона 2 Вимкнена → відправлено")

@dp.message(F.text == "Статус")
async def get_status(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/status", "GET")
    await message.answer("📡 Запит статусу відправлено...")

@dp.message(F.text == "Авто режим")
async def auto_mode(message: types.Message):
    if message.chat.id != ADMIN_ID: return
    await send_mqtt_command("smartlight/command/mode", "AUTO")
    await message.answer("🌗 Автоматичний режим активовано")

# ================== СКАРГИ ==================
@dp.message(F.text == "Подати скаргу")
async def start_complaint(message: types.Message, state: FSMContext):
    await message.answer("Напишіть текст скарги:")
    await state.set_state(ComplaintState.waiting_text)

@dp.message(ComplaintState.waiting_text)
async def process_complaint(message: types.Message, state: FSMContext):
    await bot.send_message(ADMIN_ID, f"🔔 Нова скарга:\n{message.text}")
    await message.answer("✅ Скарга надіслана адміністратору!")
    await state.clear()

# ================== ЗАПУСК ==================
async def main():
    logging.basicConfig(level=logging.INFO)
    print("🤖 Telegram бот запущено!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())