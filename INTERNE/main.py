from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routes import router
from app.notifications import router as notifications_router
from app.chat import router as chat_router
from app.projets import router as projets_router
from app.fichiers import router as fichiers_router
from app.database import init_db, engine
import os
import shutil
from datetime import datetime

# Création des dossiers nécessaires
os.makedirs("database", exist_ok=True)
os.makedirs("storage/logs", exist_ok=True)
os.makedirs("storage/backups", exist_ok=True)
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)

# Initialisation de la base de données
init_db()

# Sauvegarde automatique au démarrage
try:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = f"storage/backups/auto_backup_{timestamp}"
    os.makedirs(backup_dir, exist_ok=True)
    if os.path.exists("database/merizon.db"):
        shutil.copy2("database/merizon.db", f"{backup_dir}/merizon.db")
    if os.path.exists("storage/logs"):
        shutil.copytree("storage/logs", f"{backup_dir}/logs", dirs_exist_ok=True)
    print(f"Sauvegarde automatique effectuée : {backup_dir}")
except Exception as e:
    print(f"Erreur lors de la sauvegarde auto : {e}")

app = FastAPI(title="MERIZON HUB")

# Montage des fichiers statiques
app.mount("/static", StaticFiles(directory="static"), name="static")

# Inclusion des routes
app.include_router(router)
app.include_router(notifications_router)
app.include_router(chat_router)
app.include_router(projets_router)
app.include_router(fichiers_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)