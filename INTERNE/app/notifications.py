from fastapi import APIRouter, Request, Depends, HTTPException, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Notification, User
from app.routes import get_current_active_user
import logging

router = APIRouter(prefix="/notifications", tags=["notifications"])
templates = Jinja2Templates(directory="templates")

@router.get("/", response_class=HTMLResponse)
async def notifications_page(
    request: Request,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    notifications = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).all()
    return templates.TemplateResponse("notifications.html", {"request": request, "user": user, "notifications": notifications})

@router.post("/mark-read/{notif_id}")
async def mark_notification_read(
    notif_id: int,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    notif = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if not notif:
        raise HTTPException(status_code=404)
    notif.lu = True
    db.commit()
    return {"status": "ok"}

@router.get("/admin/send", response_class=HTMLResponse)
async def send_notification_form(
    request: Request,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403, detail="Accès réservé aux administrateurs")
    users = db.query(User).all()
    return templates.TemplateResponse("admin_notification_form.html", {"request": request, "users": users, "user": user})

@router.post("/admin/send")
async def send_notification(
    user_id: int = Form(...),
    message: str = Form(...),
    lien: str = Form(None),
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user or user.role != "admin":
        raise HTTPException(status_code=403)
    
    if user_id == 0:
        # Envoyer à tous
        all_users = db.query(User).all()
        for u in all_users:
            notif = Notification(user_id=u.id, message=message, lien=lien)
            db.add(notif)
    else:
        # Envoyer à un utilisateur spécifique
        target = db.query(User).filter(User.id == user_id).first()
        if not target:
            raise HTTPException(status_code=404, detail="Utilisateur non trouvé")
        notif = Notification(user_id=user_id, message=message, lien=lien)
        db.add(notif)
    
    db.commit()
    logging.info(f"Notification envoyée par admin {user.email}: {message}")
    return RedirectResponse(url="/admin", status_code=302)

def create_notification(db: Session, user_id: int, message: str, lien: str = None):
    notif = Notification(user_id=user_id, message=message, lien=lien)
    db.add(notif)
    db.commit()
    logging.info(f"Notification créée pour user {user_id}: {message}")