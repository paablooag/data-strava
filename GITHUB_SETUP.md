# 📤 Guía: Subir a GitHub

## Paso 1: Crear repositorio en GitHub

1. Ve a https://github.com/new
2. **Repository name**: `data-strava` (o el que prefieras)
3. **Description**: "Strava Coach Bot - Análisis de entrenamientos con IA en Telegram"
4. **Visibility**: Public o Private (tu elección)
5. **Initialize**: NO marques nada
6. Click **Create repository**

## Paso 2: Configurar Git localmente

Abre PowerShell en tu carpeta del proyecto:

```powershell
cd c:\Users\usuario\Desktop\proyectos\data-strava
```

### Si es la primera vez usando Git, configura tu usuario:
```powershell
git config --global user.name "Tu Nombre"
git config --global user.email "tu@email.com"
```

## Paso 3: Inicializar y subir

```powershell
# Inicializar git
git init

# Agregar todos los archivos
git add .

# Hacer commit
git commit -m "Inicial: Strava Coach Bot con análisis de IA"

# Agregar remote (reemplaza USUARIO con tu usuario de GitHub)
git remote add origin https://github.com/USUARIO/data-strava.git

# Cambiar rama a main
git branch -M main

# Subir los archivos
git push -u origin main
```

## Paso 4: Verifica en GitHub

1. Abre https://github.com/TU_USUARIO/data-strava
2. Deberías ver todos tus archivos

## ✅ Tu repo está listo!

Ahora puedes:
- ✅ Compartir el enlace
- ✅ Usarlo para Replit (Import from GitHub)
- ✅ Hacer cambios y hacer `git push`
- ✅ Colaborar con otros

## 💡 Comandos Git útiles

```powershell
# Ver cambios
git status

# Actualizar después de cambios
git add .
git commit -m "Descripción del cambio"
git push

# Ver historial
git log --oneline
```

## ⚠️ Importante

**NO comitees el archivo `.env`** - Ya está en `.gitignore`, así que está protegido 🔒

Otras personas verán `.env.example` para saber qué variables necesitan.
