import logging
import requests
from geopy.geocoders import Nominatim
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TELEGRAM_TOKEN = "8137622302:AAE365Y3vagf2wCU0wgQTqjqzn_jMXPyQWI"
GOOGLE_API_KEY = "AIzaSyDc9ZppRxSWta_KYESx3fCAb6k0Nku04wI"  # Замени на новый ограниченный ключ

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
geolocator = Nominatim(user_agent="helpermap_bot")

def get_address(lat, lon):
    try:
        loc = geolocator.reverse(f"{lat}, {lon}", language="ru", exactly_one=True)
        if not loc:
            return "Не определено", "Не определено"
        addr = loc.raw.get("address", {})
        city = addr.get("city") or addr.get("town") or addr.get("village") or "Не определено"
        district = addr.get("suburb") or addr.get("city_district") or addr.get("county") or "Не определено"
        return city, district
    except Exception:
        return "Ошибка", ""

def get_elevation(lat, lon):
    url = f"https://api.open-elevation.com/api/v1/lookup?locations={lat},{lon}"
    try:
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return resp.json()["results"][0]["elevation"]
    except Exception:
        return None

def google_maps_link(lat, lon):
    return f"https://www.google.com/maps?q={lat},{lon}"

def google_streetview_link(lat, lon):
    if not GOOGLE_API_KEY:
        return None
    return f"https://maps.googleapis.com/maps/api/streetview?size=640x480&location={lat},{lon}&fov=90&heading=0&pitch=0&key={GOOGLE_API_KEY}"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Отправь геолокацию или координаты (широта долгота)")

async def handle_location(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lat = update.message.location.latitude
    lon = update.message.location.longitude
    acc = update.message.location.horizontal_accuracy
    await process_coords(update, context, lat, lon, acc)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    parts = update.message.text.strip().replace(",", " ").split()
    if len(parts) != 2:
        await update.message.reply_text("Пример: 55.751244 37.618423")
        return
    try:
        lat = float(parts[0])
        lon = float(parts[1])
        await process_coords(update, context, lat, lon, None)
    except ValueError:
        await update.message.reply_text("Неверный формат")

async def process_coords(update, ctx, lat, lon, accuracy):
    city, district = get_address(lat, lon)
    elev = get_elevation(lat, lon)
    elev_str = f"{elev:.1f} м" if elev else "не определена"
    acc_str = f"\n🎯 Точность: ±{accuracy:.0f} м" if accuracy else ""
    map_link = google_maps_link(lat, lon)
    street_link = google_streetview_link(lat, lon)

    msg = (f"📍 {lat}, {lon}\n🏙️ {city}\n🗺️ {district}\n⛰️ {elev_str}{acc_str}\n\n<a href='{map_link}'>🗺️ Карта</a>")
    if street_link:
        msg += f"\n<a href='{street_link}'>📸 Панорама</a>"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🗺️ Карта", url=map_link)],
    ])
    await update.message.reply_text(msg, parse_mode="HTML", reply_markup=keyboard)

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.LOCATION, handle_location))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.run_polling()

if __name__ == "__main__":
    main()