# 🤖 Integración Telegram - Strava Coach

## Configuración del Bot de Telegram

### Paso 1: Crear el Bot
1. Abre **Telegram** y busca **@BotFather**
2. Envía `/newbot`
3. Elige un nombre (ej: "StravaCoachBot")
4. Elige un username único (ej: "strava_coach_bot")
5. **BotFather** te dará un token como:
   ```
   123456789:ABCdefGHIjklMNOpqrSTUvwxyz
   ```

### Paso 2: Guardar el Token
1. Abre el archivo `.env` en la raíz del proyecto
2. Agrega:
   ```
   TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIj klMNOpqrSTUvwxyz
   ```

### Paso 3: Obtener tu Chat ID
1. Envía cualquier mensaje a tu bot desde Telegram
2. Abre en navegador:
   ```
   https://api.telegram.org/bot123456789:ABCdefGHIjklMNOpqrSTUvwxyz/getUpdates
   ```
3. Busca `"chat":{"id":123456789}`
4. Ese número es tu **Chat ID**

### Paso 4: Sincronizar
1. Abre en navegador:
   ```
   http://127.0.0.1:5000/telegram/start/TU_CHAT_ID
   ```
   (Reemplaza `TU_CHAT_ID` con tu ID)

2. ¡Listo! Ahora recibirás notificaciones en Telegram

## Características

✅ **Notificaciones automáticas** de nuevos entrenamientos
✅ **Análisis con IA** desde Telegram
✅ **Comandos**: `/start`, `/help`, `/check`
✅ **Polling** - sin necesidad de webhook

## Funciones Disponibles (próximamente)

- `/last` - Ver último entrenamiento
- `/check` - Buscar nuevos entrenamientos
- `/stats` - Estadísticas semanales
- `/analyze` - Análisis detallado con IA
