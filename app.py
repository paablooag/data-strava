from flask import Flask, redirect, request, session, jsonify, render_template
import requests
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
import threading
from telegram_bot import start_background_polling, notify_new_activity, users_data

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

CLIENT_ID = os.getenv("STRAVA_CLIENT_ID")
CLIENT_SECRET = os.getenv("STRAVA_CLIENT_SECRET")
REDIRECT_URI = os.getenv("STRAVA_REDIRECT_URI")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

AUTH_URL = "https://www.strava.com/oauth/authorize"
TOKEN_URL = "https://www.strava.com/oauth/token"
API_URL = "https://www.strava.com/api/v3"


# =========================
# HELPERS
# =========================

def get_profile():
    return session.get("profile", {})


def score_activity(a):
    score = 5

    if a.get("average_heartrate"):
        if a["average_heartrate"] < 120:
            score += 1
        elif a["average_heartrate"] > 160:
            score -= 1

    if a.get("moving_time", 0) > 1800:
        score += 1

    if a.get("average_watts", 0) > 150:
        score += 1

    return max(1, min(score, 10))


def get_week_context(activities):
    week_ago = datetime.utcnow() - timedelta(days=7)
    week = []

    for a in activities:
        date = datetime.strptime(a["start_date"], "%Y-%m-%dT%H:%M:%SZ")
        if date > week_ago:
            week.append(a)

    return week


def parse_activity(activity):
    distance_km = round(activity.get("distance", 0) / 1000, 2)
    duration_min = round(activity.get("moving_time", 0) / 60, 1)
    activity_type = activity.get("type", "")
    
    # Calcular velocidad en km/h
    speed_kmh = round(distance_km / (duration_min / 60), 2) if duration_min > 0 else 0
    
    # Calcular pace (min/km) para running
    pace_min_km = (duration_min / distance_km) if distance_km > 0 else 0
    minutes = int(pace_min_km)
    seconds = int((pace_min_km - minutes) * 60)
    pace_str = f"{minutes}:{seconds:02d}" if distance_km > 0 else "--:--"
    
    return {
        "name": activity.get("name"),
        "description": activity.get("description"),
        "type": activity_type,
        "distance_km": distance_km,
        "duration_min": duration_min,
        "speed_kmh": speed_kmh,
        "pace_min_km": pace_str,
        "is_running": activity_type in ["Run", "TrailRun"],

        "avg_hr": activity.get("average_heartrate"),
        "max_hr": activity.get("max_heartrate"),

        "avg_watts": activity.get("average_watts"),
        "max_watts": activity.get("max_watts"),
        "weighted_watts": activity.get("weighted_average_watts"),

        "elevation": activity.get("total_elevation_gain"),
        "sport": activity.get("sport_type")
    }


def ask_llama(prompt):
    res = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "llama3",
            "prompt": prompt,
            "stream": False
        }
    )

    return res.json()["response"]


# =========================
# ROUTES
# =========================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login")
def login():
    url = (
        f"{AUTH_URL}"
        f"?client_id={CLIENT_ID}"
        f"&response_type=code"
        f"&redirect_uri={REDIRECT_URI}"
        f"&approval_prompt=force"
        f"&scope=activity:read_all"
    )
    return redirect(url)


@app.route("/callback")
def callback():
    code = request.args.get("code")

    res = requests.post(TOKEN_URL, data={
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "code": code,
        "grant_type": "authorization_code"
    })

    data = res.json()
    session["access_token"] = data["access_token"]

    return redirect("/activities")


@app.route("/logout")
def logout():
    session.clear()
    return "Sesión cerrada"


@app.route("/profile", methods=["GET", "POST"])
def profile():

    if request.method == "POST":
        session["profile"] = {
            "goal": request.form["goal"],
            "age": request.form["age"],
            "weight": request.form["weight"],
            "height": request.form["height"],
            "experience": request.form["experience"]
        }

        return redirect("/activities")

    return render_template("profile.html")


@app.route("/activities")
def activities():
    token = session.get("access_token")

    res = requests.get(
        f"{API_URL}/athlete/activities",
        headers={"Authorization": f"Bearer {token}"}
    )

    return render_template("activities.html", activities=res.json())

def get_activity_streams(activity_id, token):

    res = requests.get(
        f"{API_URL}/activities/{activity_id}/streams",
        headers={"Authorization": f"Bearer {token}"},
        params={
            "keys": "time,heartrate,watts,velocity_smooth",
            "key_by_type": "true"
        }
    )

    return res.json()

# =========================
# ANALYZE SINGLE (MEJORADO)
# =========================

@app.route("/analyze/<int:activity_id>")
def analyze(activity_id):

    token = session.get("access_token")
    streams = get_activity_streams(activity_id, token)

    res = requests.get(
        f"{API_URL}/activities/{activity_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    activity = parse_activity(res.json())

    profile = get_profile()

    speed_text = f"{activity['pace_min_km']} min/km" if activity['is_running'] else f"{activity['speed_kmh']} km/h"
    
    prompt = f"""
Eres un entrenador deportivo profesional.

ATLETA:
- Objetivo: {profile.get('goal')}
- Nivel: {profile.get('experience')}

ENTRENAMIENTO:
- Título: {activity['name']}
- Tipo: {activity['type']}
- Distancia: {activity['distance_km']} km
- Duración: {activity['duration_min']} min
- Velocidad promedio: {speed_text}
- FC media: {activity['avg_hr']}
- Potencia media: {activity['avg_watts']}

RESPONDE:

🔥 RESUMEN
⭐ NOTA
🎯 ANÁLISIS
⚠️ MEJORAS
🏁 RECOMENDACIÓN
"""

    review = ask_llama(prompt)

    return render_template(
    "analysis.html",
    activity=activity,
    review=review,
    streams=streams
)
# =========================
# ANALYZE LATEST (MEJORADO)
# =========================

@app.route("/analyze/latest")
def analyze_latest():

    token = session.get("access_token")

    if not token:
        return {"error": "No auth"}

    res = requests.get(
        f"{API_URL}/athlete/activities",
        headers={"Authorization": f"Bearer {token}"}
    )

    activities = res.json()

    if not activities:
        return {"error": "No activities"}

    last = activities[0]
    data = parse_activity(last)

    profile = get_profile()

    week = get_week_context(activities)

    total_sessions = len(week)
    total_time = sum(a["moving_time"] for a in week) / 60
    total_distance = sum(a["distance"] for a in week) / 1000

    activity_score = score_activity(last)

    prompt = f"""
Eres un entrenador deportivo profesional.

ATLETA:
- Objetivo: {profile.get('goal')}
- Nivel: {profile.get('experience')}

SEMANA:
- sesiones: {total_sessions}
- tiempo total: {round(total_time,1)} min
- distancia total: {round(total_distance,1)} km

ENTRENAMIENTO:
- tipo: {data['type']}
- distancia: {data['distance_km']} km
- duración: {data['duration_min']} min
- FC media: {data['avg_hr']}
- FC máxima: {data['max_hr']}
- potencia media: {data['avg_watts']}
- nota interna: {activity_score}/10

REGLAS:
- si nota >= 9 → NO recomiendes nada
- usa contexto semanal para decidir fatiga

RESPONDE:

🔥 RESUMEN
⭐ NOTA FINAL (1-10)
🎯 ANÁLISIS DEL OBJETIVO
📊 ESTADO SEMANAL
⚠️ PROBLEMAS O NO
🏁 RECOMENDACIÓN (solo si aplica)
"""

    review = ask_llama(prompt)

    return {
        "data": data,
        "week": {
            "sessions": total_sessions,
            "time_min": total_time,
            "distance_km": total_distance
        },
        "score": activity_score,
        "review": review
    }


# =========================
# TELEGRAM BOT ROUTES
# =========================

@app.route("/telegram/start/<chat_id>")
def telegram_start(chat_id):
    """Enlaza un chat_id de Telegram con la sesión"""
    try:
        chat_id = int(chat_id)
        access_token = session.get("access_token")
        session["telegram_chat_id"] = chat_id
        
        # Guardar en users_data con el token para que el bot acceda a Strava
        if chat_id not in users_data:
            users_data[chat_id] = {"last_activity_id": None}
        
        users_data[chat_id]["access_token"] = access_token
        
        from telegram_bot import send_message
        send_message(chat_id, "✅ ¡Tu cuenta está vinculada! Recibirás notificaciones de nuevos entrenamientos.\n\nUsa /help para ver comandos disponibles.")
        
        return render_template("index.html")
    except Exception as e:
        print(f"❌ Error vinculando Telegram: {e}")
        return {"error": str(e)}, 500

@app.route("/telegram/sync")
def telegram_sync():
    """Sincroniza entrenamientos nuevos y envía notificaciones"""
    token = session.get("access_token")
    
    if not token:
        return {"error": "No auth", "synced": False}, 401

    res = requests.get(
        f"{API_URL}/athlete/activities",
        headers={"Authorization": f"Bearer {token}"}
    )

    activities = res.json()
    synced_count = 0
    
    if activities and TELEGRAM_BOT_TOKEN:
        last_activity = activities[0]
        
        # Notificar a cada usuario activo
        for user_chat_id in list(users_data.keys()):
            user_data = users_data.get(user_chat_id, {})
            
            if user_data.get("last_activity_id") != last_activity.get("id"):
                if notify_new_activity(user_chat_id, last_activity):
                    users_data[user_chat_id]["last_activity_id"] = last_activity.get("id")
                    synced_count += 1
    
    return {
        "synced": True,
        "notifications_sent": synced_count,
        "total_users": len(users_data)
    }

@app.route("/telegram/status")
def telegram_status():
    """Muestra estado del bot de Telegram"""
    return {
        "bot_enabled": bool(TELEGRAM_BOT_TOKEN),
        "active_users": len(users_data),
        "users": list(users_data.keys())
    }

@app.route("/telegram/analyze/<int:activity_id>/<int:chat_id>")
def telegram_analyze(activity_id, chat_id):
    """Analiza un entrenamiento y envía el resultado por Telegram"""
    try:
        # Obtener token del usuario
        user_data = users_data.get(chat_id, {})
        token = user_data.get("access_token")
        
        if not token:
            from telegram_bot import send_message
            send_message(chat_id, "❌ Error: No tengo tu token de Strava. Vincula tu cuenta de nuevo.")
            return {"error": "No token"}, 400
        
        # Obtener datos de la actividad
        streams = get_activity_streams(activity_id, token)
        
        res = requests.get(
            f"{API_URL}/activities/{activity_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        activity = parse_activity(res.json())
        profile = get_profile()
        
        speed_text = f"{activity['pace_min_km']} min/km" if activity['is_running'] else f"{activity['speed_kmh']} km/h"
        
        prompt = f"""
Eres un entrenador deportivo profesional.

ATLETA:
- Objetivo: {profile.get('goal', 'No especificado')}
- Nivel: {profile.get('experience', 'No especificado')}

ENTRENAMIENTO:
- Título: {activity['name']}
- Tipo: {activity['type']}
- Distancia: {activity['distance_km']} km
- Duración: {activity['duration_min']} min
- Velocidad promedio: {speed_text}
- FC media: {activity['avg_hr']}
- Potencia media: {activity['avg_watts']}

RESPONDE DE FORMA CONCISA (máximo 500 caracteres):

🔥 RESUMEN
⭐ NOTA
🎯 ANÁLISIS
⚠️ MEJORAS
"""
        
        review = ask_llama(prompt)
        
        # Enviar análisis por Telegram
        from telegram_bot import send_message
        
        analysis_text = (
            f"<b>🧠 Análisis: {activity['name']}</b>\n\n"
            f"📊 <b>Datos:</b>\n"
            f"• Tipo: {activity['type']}\n"
            f"• Distancia: {activity['distance_km']} km\n"
            f"• Duración: {activity['duration_min']} min\n"
            f"• Velocidad: {speed_text}\n\n"
            f"<b>🤖 Análisis IA:</b>\n\n"
            f"{review}"
        )
        
        send_message(chat_id, analysis_text)
        
        return {"analyzed": True, "activity_id": activity_id}
    
    except Exception as e:
        print(f"❌ Error analizando: {e}")
        from telegram_bot import send_message
        send_message(chat_id, f"❌ Error analizando el entrenamiento: {str(e)}")
        return {"error": str(e)}, 500


# =========================
# TELEGRAM BOT
# =========================

# Almacenar datos de usuarios (será manejado por telegram_bot.py)

if __name__ == "__main__":
    # Iniciar bot de Telegram en thread separado
    if TELEGRAM_BOT_TOKEN:
        print("🚀 Iniciando bot de Telegram...")
        start_background_polling()
    
    # En producción, usar puerto de la variable de entorno
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)