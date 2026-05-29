# 🏃‍♂️ Strava Coach Bot

Un bot inteligente de Telegram que analiza tus entrenamientos de Strava usando IA (Llama3). Recibe notificaciones automáticas, ve tus últimos entrenamientos y obtén análisis personalizados de cada uno.

## ✨ Características

- 🤖 **Análisis con IA**: Cada entrenamiento analizado por Llama3
- 📱 **Bot Telegram**: Interactúa directamente desde Telegram
- 🎯 **Últimos 5 entrenamientos**: Selecciona y analiza cualquiera
- 🔔 **Notificaciones automáticas**: Cuando registras un entrenamiento en Strava
- 📊 **Métricas personalizadas**: Velocidad, pace, FC, potencia
- 🚀 **Desplegable en la nube**: Replit, Heroku, etc.

## 🛠️ Requisitos

- Python 3.11+
- Cuenta de Strava
- Bot de Telegram
- Llama3 (Ollama) instalado localmente
- Token de Strava API
- Token de Bot de Telegram

## 📥 Instalación Local

### 1. Clonar el repositorio
```bash
git clone https://github.com/TU_USUARIO/data-strava.git
cd data-strava
```

### 2. Crear entorno virtual
```bash
python -m venv venv

# En Windows:
venv\Scripts\activate

# En macOS/Linux:
source venv/bin/activate
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno
Copia `.env.example` a `.env` y rellena tus credenciales:
```bash
cp .env.example .env
```

Abre `.env` y completa:
```env
# Strava
STRAVA_CLIENT_ID=tu_client_id
STRAVA_CLIENT_SECRET=tu_client_secret
STRAVA_REDIRECT_URI=http://localhost:5000/callback

# Telegram
TELEGRAM_BOT_TOKEN=tu_telegram_bot_token

# Flask
SECRET_KEY=tu_secret_key_aleatorio
```

## 🔑 Obtener Credenciales

### Strava API
1. Ve a https://www.strava.com/settings/api
2. Crea una aplicación
3. Copia `Client ID` y `Client Secret`

### Bot de Telegram
1. Abre Telegram y busca **@BotFather**
2. Envía `/newbot`
3. Sigue los pasos y copia el token
4. Envía un mensaje al bot
5. Obtén tu Chat ID:
   ```
   https://api.telegram.org/botTU_TOKEN/getUpdates
   ```

## 🚀 Ejecutar Localmente

```bash
python app.py
```

Verás:
```
🚀 Iniciando bot de Telegram...
✅ Thread del bot iniciado
* Running on http://127.0.0.1:5000
```

### Vincular Telegram
Abre en el navegador:
```
http://localhost:5000/telegram/start/TU_CHAT_ID
```

## 📱 Comandos del Bot

| Comando | Descripción |
|---------|------------|
| `/start` | Activar notificaciones |
| `/recent` | Ver últimos 5 entrenamientos |
| `/check` | Buscar nuevos entrenamientos |
| `/help` | Ver lista de comandos |
| `/stop` | Desactivar notificaciones |

## 🌐 Desplegar en la Nube (Replit)

### 1. Crear cuenta en Replit
Ve a https://replit.com y crea una cuenta

### 2. Importar proyecto
- Click en **+ Create**
- Selecciona **Import from GitHub** (o sube los archivos)

### 3. Configurar variables de entorno
- Ve a **Secrets** (🔐 a la izquierda)
- Agrega:
```
STRAVA_CLIENT_ID = tu_valor
STRAVA_CLIENT_SECRET = tu_valor
STRAVA_REDIRECT_URI = https://nombre-proyecto.replit.dev/callback
TELEGRAM_BOT_TOKEN = tu_valor
SECRET_KEY = tu_valor
```

### 4. Actualizar Strava
1. Ve a https://www.strava.com/settings/api
2. Cambia `Authorization Callback Domain` a: `nombre-proyecto.replit.dev`

### 5. Ejecutar
- Click en **Run**
- Tu app estará en: `https://nombre-proyecto.replit.dev`

### 6. Vincular Telegram
```
https://nombre-proyecto.replit.dev/telegram/start/TU_CHAT_ID
```

## 🏗️ Estructura del Proyecto

```
data-strava/
├── app.py                 # App principal Flask + rutas Telegram
├── telegram_bot.py        # Bot de Telegram (polling)
├── templates/
│   ├── base.html         # Template base
│   ├── index.html        # Página inicio
│   ├── activities.html   # Listado entrenamientos
│   ├── analysis.html     # Análisis detallado
│   └── profile.html      # Perfil del usuario
├── requirements.txt       # Dependencias Python
├── .env.example          # Variables de ejemplo
├── .gitignore            # Archivos a ignorar en Git
├── Procfile              # Para Heroku
├── runtime.txt           # Versión Python
└── README.md             # Este archivo
```

## 🎯 Flujo de Trabajo

```
1. Usuario inicia sesión con Strava
2. Completa su perfil (objetivo, nivel, etc)
3. Vincula su Chat ID de Telegram
4. Recibe notificaciones automáticas de nuevos entrenamientos
5. Puede usar /recent para ver últimos 5
6. Al clickear uno, se analiza automáticamente con llama3
7. Recibe análisis personalizado en Telegram
```

## ⚙️ Configuración Avanzada

### Cambiar intervalo de polling
En `telegram_bot.py`, línea de `time.sleep()`:
```python
time.sleep(1)  # Cambiar a 5, 10, etc segundos
```

### Cambiar número de entrenamientos en `/recent`
En `telegram_bot.py`, función `handle_message()`:
```python
activities = get_user_activities(user["access_token"], limit=10)  # De 5 a 10
```

### Ajustar prompt de IA
En `telegram_bot.py`, en la función `handle_callback()`, modifica el `prompt`:
```python
prompt = f"""Tu prompt personalizado aquí..."""
```

## 🐛 Troubleshooting

### "TELEGRAM_BOT_TOKEN no configurado"
- Verifica que `.env` tiene el token correcto
- Restart la app

### "No auth" en rutas
- Debes estar logueado en Strava primero
- Ve a http://localhost:5000/login

### Bot no responde en Telegram
- Verifica que le enviaste un mensaje primero
- Checkea los logs en la terminal

### Error de importación en Replit
```bash
pip install -r requirements.txt
```

## 📊 Métricas Disponibles

Para **Running**:
- Pace (min/km)
- Distancia
- Duración
- FC promedio
- Elevación

Para **Ciclismo**:
- Velocidad (km/h)
- Distancia
- Duración
- Potencia promedio
- Elevación

## 🤝 Contribuir

Las contribuciones son bienvenidas. Para cambios importantes:
1. Fork el proyecto
2. Crea una rama (`git checkout -b feature/mejora`)
3. Commit los cambios (`git commit -am 'Agrega mejora'`)
4. Push a la rama (`git push origin feature/mejora`)
5. Abre un Pull Request

## 📝 Licencia

Este proyecto está bajo la licencia MIT. Ver LICENSE para más detalles.

## 💬 Soporte

¿Preguntas? Abre un issue en GitHub o contacta al creador.

---

**Hecho con ❤️ para los atletas que quieren mejorar** 🏃‍♂️🚴‍♂️⛹️
