from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Fichier, User, Projet
from app.routes import get_current_active_user
import os
import shutil
import logging
from datetime import datetime

router = APIRouter(prefix="/fichiers", tags=["fichiers"])
templates = Jinja2Templates(directory="templates")

UPLOAD_DIR = "storage/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.get("/", response_class=HTMLResponse)
async def fichiers_list(
    request: Request,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    fichiers = db.query(Fichier).all()
    return templates.TemplateResponse("fichiers.html", {"request": request, "user": user, "fichiers": fichiers})

@router.get("/upload", response_class=HTMLResponse)
async def upload_form(
    request: Request,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    projets = db.query(Projet).all()
    return templates.TemplateResponse("fichier_upload.html", {"request": request, "user": user, "projets": projets})

@router.post("/upload")
async def upload_fichier(
    fichier: UploadFile = File(...),
    projet_id: int = Form(None),
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    nom_fichier = fichier.filename.replace("/", "_").replace("\\", "_")
    date_str = datetime.now().strftime("%Y%m%d")
    upload_subdir = os.path.join(UPLOAD_DIR, date_str)
    os.makedirs(upload_subdir, exist_ok=True)
    chemin = os.path.join(upload_subdir, nom_fichier)
    base, ext = os.path.splitext(chemin)
    compteur = 1
    while os.path.exists(chemin):
        chemin = f"{base}_{compteur}{ext}"
        compteur += 1
    try:
        with open(chemin, "wb") as buffer:
            shutil.copyfileobj(fichier.file, buffer)
    except Exception as e:
        logging.error(f"Erreur upload: {e}")
        raise HTTPException(status_code=500, detail="Erreur lors de la sauvegarde")
    taille = os.path.getsize(chemin)
    db_fichier = Fichier(
        nom_fichier=nom_fichier,
        chemin=chemin,
        taille=taille,
        type_mime=fichier.content_type,
        uploaded_by=user.id,
        projet_id=projet_id if projet_id else None
    )
    db.add(db_fichier)
    db.commit()
    logging.info(f"Fichier uploadé par {user.email}: {nom_fichier}")
    return RedirectResponse(url="/fichiers", status_code=302)

@router.get("/download/{fichier_id}")
async def download_fichier(
    fichier_id: int,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    fichier = db.query(Fichier).filter(Fichier.id == fichier_id).first()
    if not fichier:
        raise HTTPException(status_code=404)
    return FileResponse(fichier.chemin, filename=fichier.nom_fichier)

@router.post("/delete/{fichier_id}")
async def delete_fichier(
    fichier_id: int,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    fichier = db.query(Fichier).filter(Fichier.id == fichier_id).first()
    if not fichier:
        raise HTTPException(status_code=404)
    try:
        os.remove(fichier.chemin)
    except OSError as e:
        logging.error(f"Erreur suppression fichier {fichier.chemin}: {e}")
    db.delete(fichier)
    db.commit()
    logging.info(f"Fichier supprimé par {user.email}: {fichier.nom_fichier}")
    return RedirectResponse(url="/fichiers", status_code=302)