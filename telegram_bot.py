import requests
import os
from datetime import datetime
from dotenv import load_dotenv
import threading
import time
import json

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}" if TELEGRAM_TOKEN else None
STRAVA_API = "https://www.strava.com/api/v3"

# Almacenar chat_id y datos del usuario
users_data = {}
offset = 0


def send_message(chat_id, text, parse_mode="HTML"):
    """Envía mensaje a un usuario por Telegram"""
    if not TELEGRAM_API:
        print("❌ TELEGRAM_BOT_TOKEN no configurado")
        return False
    
    try:
        res = requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": parse_mode
            },
            timeout=5
        )
        if res.status_code == 200:
            print(f"✉️ Mensaje enviado a {chat_id}")
            return True
        else:
            print(f"❌ Error enviando mensaje: {res.text}")
            return False
    except Exception as e:
        print(f"❌ Error enviando mensaje: {e}")
        return False


def send_message_with_buttons(chat_id, text, buttons):
    """Envía mensaje con botones inline"""
    if not TELEGRAM_API:
        return False
    
    try:
        keyboard = {
            "inline_keyboard": buttons
        }
        
        res = requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "reply_markup": keyboard
            },
            timeout=5
        )
        
        if res.status_code == 200:
            print(f"✉️ Mensaje con botones enviado a {chat_id}")
            return True
        else:
            print(f"❌ Error: {res.text}")
            return False
    except Exception as e:
        print(f"❌ Error enviando botones: {e}")
        return False


def answer_callback(callback_query_id, text):
    """Responde a un callback (click en botón)"""
    if not TELEGRAM_API:
        return False
    
    try:
        requests.post(
            f"{TELEGRAM_API}/answerCallbackQuery",
            json={
                "callback_query_id": callback_query_id,
                "text": text,
                "show_alert": False
            },
            timeout=5
        )
        return True
    except Exception as e:
        print(f"❌ Error en callback: {e}")
        return False


def get_updates(offset=0):
    """Obtiene nuevos mensajes de Telegram"""
    if not TELEGRAM_API:
        return []
    
    try:
        res = requests.get(
            f"{TELEGRAM_API}/getUpdates",
            params={"offset": offset, "timeout": 30},
            timeout=35
        )
        return res.json().get("result", [])
    except Exception as e:
        print(f"❌ Error obteniendo updates: {e}")
        return []


def get_user_activities(access_token, limit=5):
    """Obtiene los últimos entrenamientos del usuario"""
    try:
        res = requests.get(
            f"{STRAVA_API}/athlete/activities",
            headers={"Authorization": f"Bearer {access_token}"},
            params={"per_page": limit}
        )
        return res.json()
    except Exception as e:
        print(f"❌ Error obteniendo actividades: {e}")
        return []


def handle_callback(update):
    """Maneja clicks en botones"""
    callback_query = update.get("callback_query", {})
    callback_id = callback_query.get("id")
    chat_id = callback_query.get("message", {}).get("chat", {}).get("id")
    data = callback_query.get("data", "")
    
    if not data or not chat_id:
        return
    
    print(f"📌 Callback: {data} from {chat_id}")
    
    # Callback format: "analyze_ACTIVITY_ID"
    if data.startswith("analyze_"):
        activity_id = int(data.replace("analyze_", ""))
        user_data = users_data.get(chat_id, {})
        access_token = user_data.get("access_token")
        
        if not access_token:
            send_message(chat_id, "❌ Error: No tengo tu token de Strava. Vincula tu cuenta de nuevo.")
            answer_callback(callback_id, "❌ Error de autenticación")
            return
        
        # Mostrar que está procesando
        send_message(chat_id, "⏳ Analizando entrenamiento con IA... (esto puede tomar hasta 30 segundos)")
        answer_callback(callback_id, "✅ Procesando...")
        
        # Analizar el entrenamiento
        try:
            from app import API_URL, parse_activity, get_activity_streams, ask_llama
            
            # Obtener datos
            res = requests.get(
                f"{API_URL}/activities/{activity_id}",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            if res.status_code != 200:
                send_message(chat_id, "❌ No encontré ese entrenamiento")
                return
            
            activity = parse_activity(res.json())
            
            # Obtener streams
            try:
                streams = get_activity_streams(activity_id, access_token)
            except:
                streams = {}
            
            # Crear prompt
            speed_text = f"{activity['pace_min_km']} min/km" if activity['is_running'] else f"{activity['speed_kmh']} km/h"
            
            prompt = f"""Eres un entrenador deportivo profesional. Analiza este entrenamiento de forma CONCISA (máximo 600 caracteres).

ENTRENAMIENTO:
- Título: {activity['name']}
- Tipo: {activity['type']}
- Distancia: {activity['distance_km']} km
- Duración: {activity['duration_min']} min
- Velocidad: {speed_text}
- FC media: {activity['avg_hr']}

FORMATO (usa emojis):
🔥 RESUMEN (1 línea)
⭐ NOTA (1-10)
🎯 ANÁLISIS (2 líneas)
⚠️ MEJORAS (1 línea)"""
            
            # Obtener análisis
            review = ask_llama(prompt)
            
            # Enviar análisis
            analysis_text = (
                f"<b>🧠 {activity['name']}</b>\n\n"
                f"📊 {activity['type']} | {activity['distance_km']}km | {activity['duration_min']}min\n\n"
                f"<b>Análisis:</b>\n{review}"
            )
            
            send_message(chat_id, analysis_text)
            
        except Exception as e:
            print(f"❌ Error analizando: {e}")
            send_message(chat_id, f"❌ Error analizando: {str(e)[:100]}")

        
        # Aquí se procesará desde app.py


def handle_message(update):
    """Procesa mensajes recibidos de Telegram"""
    message = update.get("message", {})
    chat_id = message.get("chat", {}).get("id")
    text = message.get("text", "").strip()
    user_name = message.get("from", {}).get("first_name", "Usuario")

    if not chat_id or not text:
        return

    print(f"📨 Mensaje de {user_name}: {text}")

    user = users_data.get(chat_id, {})

    # Comandos disponibles
    if text == "/start":
        users_data[chat_id] = {
            "username": user_name,
            "last_activity_id": None,
            "created_at": datetime.utcnow()
        }
        send_message(
            chat_id,
            f"🏃‍♂️ ¡Hola {user_name}! Soy tu Strava Coach Bot.\n\n"
            "Comandos:\n"
            "📊 /recent - Ver últimos 5 entrenamientos\n"
            "🔄 /check - Buscar nuevos entrenamientos\n"
            "📋 /help - Ver más opciones"
        )

    elif text == "/help":
        send_message(
            chat_id,
            "<b>📋 Comandos disponibles:</b>\n\n"
            "/recent - Mostrar últimos 5 entrenamientos\n"
            "/check - Busca nuevos entrenamientos\n"
            "/stats - Estadísticas de la semana\n"
            "/stop - Dejar de recibir notificaciones\n"
            "/start - Volver a activar"
        )

    elif text == "/recent":
        if not user.get("access_token"):
            send_message(
                chat_id,
                "❌ Primero debes vincular tu cuenta.\n"
                "Abre en navegador: http://localhost:5000/telegram/start/" + str(chat_id) + "\n"
                "(o la URL de tu servidor en la nube)"
            )
            return
        
        # Obtener actividades
        activities = get_user_activities(user["access_token"], limit=5)
        
        if not activities:
            send_message(chat_id, "❌ No hay entrenamientos registrados")
            return
        
        # Crear botones
        buttons = []
        for i, activity in enumerate(activities):
            distance = round(activity.get("distance", 0) / 1000, 2)
            duration = round(activity.get("moving_time", 0) / 60, 1)
            date = activity.get("start_date", "")[:10]
            activity_id = activity.get("id")
            
            label = f"📌 {activity.get('name', 'Sin nombre')[:20]} ({distance}km)"
            
            buttons.append([{
                "text": label,
                "callback_data": f"analyze_{activity_id}"
            }])
        
        send_message_with_buttons(
            chat_id,
            "🏃 <b>Últimos 5 entrenamientos:</b>\n\n"
            "Elige uno para analizar:",
            buttons
        )

    elif text == "/check":
        send_message(
            chat_id,
            "⏳ Comprobando nuevos entrenamientos...\n"
            "Los verás en breve 🔄"
        )

    elif text == "/stop":
        if chat_id in users_data:
            del users_data[chat_id]
        send_message(chat_id, "❌ Notificaciones desactivadas. Usa /start para reactivar.")

    else:
        send_message(
            chat_id,
            f"🤔 No entiendo '{text}'\n\n"
            "Usa /help para ver los comandos disponibles."
        )


def start_polling():
    """Inicia el polling de Telegram"""
    global offset
    
    if not TELEGRAM_API:
        print("❌ Bot de Telegram no configurado (falta TELEGRAM_BOT_TOKEN)")
        return
    
    print("🤖 Bot de Telegram iniciado (Polling)...")

    while True:
        try:
            updates = get_updates(offset)

            for update in updates:
                update_id = update.get("update_id")
                
                # Manejar callbacks (clicks en botones)
                if "callback_query" in update:
                    handle_callback(update)
                # Manejar mensajes
                elif "message" in update:
                    handle_message(update)
                
                offset = update_id + 1

            if updates:
                print(f"✅ Procesados {len(updates)} updates")

            time.sleep(1)  # Esperar 1 segundo entre consultas

        except Exception as e:
            print(f"❌ Error en polling: {e}")
            time.sleep(5)


def notify_new_activity(chat_id, activity):
    """Notifica sobre un nuevo entrenamiento"""
    try:
        distance = round(activity.get("distance", 0) / 1000, 2)
        duration = round(activity.get("moving_time", 0) / 60, 1)
        activity_type = activity.get("type", "Actividad")
        activity_name = activity.get("name", "Sin nombre")
        activity_id = activity.get("id")

        buttons = [[{
            "text": "🔍 Analizar",
            "callback_data": f"analyze_{activity_id}"
        }]]

        send_message_with_buttons(
            chat_id,
            f"🎉 <b>¡Nuevo entrenamiento!</b>\n\n"
            f"📌 <b>{activity_name}</b>\n"
            f"🏃 {activity_type}\n"
            f"📏 {distance} km | ⏱ {duration} min",
            buttons
        )
        return True
    except Exception as e:
        print(f"❌ Error notificando actividad: {e}")
        return False


def start_background_polling():
    """Inicia el polling en un thread separado (daemon)"""
    if not TELEGRAM_API:
        print("⚠️ Bot de Telegram no habilitado")
        return
    
    thread = threading.Thread(target=start_polling, daemon=True)
    thread.start()
    print("✅ Thread del bot iniciado")


def get_active_users():
    """Retorna lista de usuarios activos"""
    return list(users_data.keys())

