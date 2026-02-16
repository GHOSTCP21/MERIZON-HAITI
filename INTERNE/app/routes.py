from fastapi import APIRouter, Request, Depends, HTTPException, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import os
import shutil
import logging

from app.database import get_db
from app import auth, models
from app.security import create_access_token, decode_token, ACCESS_TOKEN_EXPIRE_MINUTES

router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Configuration du logger pour les logs système
logging.basicConfig(
    filename="storage/logs/system.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ------------------- Dépendance pour récupérer l'utilisateur courant -------------------
async def get_current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return None
    payload = decode_token(token)
    if payload is None:
        return None
    user_id = payload.get("sub")
    if user_id is None:
        return None
    user = db.query(models.User).filter(models.User.id == int(user_id)).first()
    return user

async def get_current_active_user(current_user = Depends(get_current_user)):
    if not current_user or not current_user.active:
        return None
    return current_user

# ------------------- Pages publiques -------------------
@router.get("/", response_class=HTMLResponse)
async def home(request: Request, user = Depends(get_current_user)):
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return RedirectResponse(url="/login", status_code=302)

@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, user = Depends(get_current_user)):
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("login.html", {"request": request})

@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request, user = Depends(get_current_user)):
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("register.html", {"request": request})

# ------------------- Pages protégées -------------------
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, user = Depends(get_current_active_user)):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse("dashboard.html", {"request": request, "user": user})

@router.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request, user = Depends(get_current_active_user), db: Session = Depends(get_db)):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Accès interdit")
    users = db.query(models.User).all()
    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "users": users,
            "user": user,           # pour sidebar.html
            "current_user": user     # pour admin.html (condition)
        }
    )

# ------------------- Actions d'authentification -------------------
@router.post("/login")
async def login_post(
    response: Response,  # ← on garde ce paramètre
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = auth.authenticate_user(db, email, password)
    if not user:
        logging.warning(f"Tentative de connexion échouée pour {email}")
        return templates.TemplateResponse("login.html", {"request": {}, "error": "Email ou mot de passe incorrect"})
    if not user.active:
        return templates.TemplateResponse("login.html", {"request": {}, "error": "Compte désactivé. Contactez l'admin."})

    auth.update_last_login(db, user.id)

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )

    # ⚠️ Solution 1 : Créer une RedirectResponse ET lui ajouter le cookie
    redirect = RedirectResponse(url="/dashboard", status_code=302)
    redirect.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        secure=False,
        samesite="lax",
        path="/"
    )
    logging.info(f"Connexion réussie : {user.email}")
    return redirect

@router.post("/register")
async def register_post(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    organisation: str = Form(...),
    role: str = Form(...),
    db: Session = Depends(get_db)
):
    # Vérifications
    if password != confirm_password:
        return templates.TemplateResponse("register.html", {"request": {}, "error": "Les mots de passe ne correspondent pas"})

    # Vérification longueur du mot de passe (bcrypt limite à 72 bytes)
    if len(password.encode('utf-8')) > 72:
        return templates.TemplateResponse("register.html", {"request": {}, "error": "Le mot de passe est trop long (maximum 72 bytes)."})

    existing = auth.get_user_by_email(db, email)
    if existing:
        return templates.TemplateResponse("register.html", {"request": {}, "error": "Cet email est déjà utilisé"})

    # Création
    user = auth.create_user(db, name, email, password, organisation, role)
    logging.info(f"Nouvel utilisateur créé : {email} ({organisation} - {role})")

    return RedirectResponse(url="/login?registered=1", status_code=302)

@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/login")
    response.delete_cookie(
        key="access_token",
        path="/",
        secure=False,
        httponly=True,
        samesite="lax"
    )
    return response

# ------------------- Actions admin -------------------
@router.post("/admin/toggle/{user_id}")
async def toggle_user(
    user_id: int,
    user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Accès interdit")
    target = db.query(models.User).filter(models.User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    if target.id == user.id:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas vous désactiver vous-même")

    target.active = not target.active
    db.commit()
    logging.info(f"Admin {user.email} a {'activé' if target.active else 'désactivé'} le compte de {target.email}")
    return RedirectResponse(url="/admin", status_code=302)

@router.post("/admin/promote/{user_id}")
async def promote_user(
    user_id: int,
    user = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Accès interdit")
    target = db.query(models.User).filter(models.User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    if target.id == user.id:
        raise HTTPException(status_code=400, detail="Action non autorisée sur vous-même")

    if target.role == "admin":
        target.role = "staff"
    else:
        target.role = "admin"
    db.commit()
    logging.info(f"Admin {user.email} a changé le rôle de {target.email} en {target.role}")
    return RedirectResponse(url="/admin", status_code=302)

# ------------------- Backup -------------------
@router.post("/admin/backup")
async def backup_now(user = Depends(get_current_active_user)):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Accès interdit")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = f"storage/backups/backup_{timestamp}"
    os.makedirs(backup_dir, exist_ok=True)

    # Copie de la base de données
    shutil.copy2("database/merizon.db", f"{backup_dir}/merizon.db")
    # Copie des logs
    shutil.copytree("storage/logs", f"{backup_dir}/logs", dirs_exist_ok=True)

    logging.info(f"Sauvegarde effectuée par admin {user.email} : {backup_dir}")
    return RedirectResponse(url="/admin?backup_success=1", status_code=302)