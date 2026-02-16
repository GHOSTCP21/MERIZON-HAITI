from fastapi import APIRouter, Request, Depends, HTTPException, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Projet, Tache, User
from app.routes import get_current_active_user
from datetime import datetime
import logging

router = APIRouter(prefix="/projets", tags=["projets"])
templates = Jinja2Templates(directory="templates")

@router.get("/", response_class=HTMLResponse)
async def projets_list(
    request: Request,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    projets = db.query(Projet).all()
    return templates.TemplateResponse("projets.html", {"request": request, "user": user, "projets": projets})

@router.get("/creer", response_class=HTMLResponse)
async def creer_projet_form(
    request: Request,
    user: User = Depends(get_current_active_user)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse("projet_form.html", {"request": request, "user": user})

@router.post("/creer")
async def creer_projet(
    nom: str = Form(...),
    description: str = Form(""),
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    projet = Projet(nom=nom, description=description, createur_id=user.id)
    db.add(projet)
    db.commit()
    logging.info(f"Projet créé par {user.email}: {nom}")
    return RedirectResponse(url="/projets", status_code=302)

@router.get("/{projet_id}", response_class=HTMLResponse)
async def projet_detail(
    projet_id: int,
    request: Request,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    projet = db.query(Projet).filter(Projet.id == projet_id).first()
    if not projet:
        raise HTTPException(status_code=404)
    taches = db.query(Tache).filter(Tache.projet_id == projet_id).all()
    return templates.TemplateResponse("projet_detail.html", {"request": request, "user": user, "projet": projet, "taches": taches})

@router.post("/{projet_id}/tache")
async def ajouter_tache(
    projet_id: int,
    titre: str = Form(...),
    description: str = Form(""),
    assigne_a: int = Form(None),
    date_echeance: str = Form(None),
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    projet = db.query(Projet).filter(Projet.id == projet_id).first()
    if not projet:
        raise HTTPException(status_code=404)
    echeance = None
    if date_echeance:
        try:
            echeance = datetime.strptime(date_echeance, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Format de date invalide")
    tache = Tache(
        projet_id=projet_id,
        titre=titre,
        description=description,
        assigne_a=assigne_a,
        date_echeance=echeance
    )
    db.add(tache)
    db.commit()
    logging.info(f"Tâche ajoutée au projet {projet_id} par {user.email}")
    return RedirectResponse(url=f"/projets/{projet_id}", status_code=302)

@router.post("/tache/{tache_id}/statut")
async def changer_statut_tache(
    tache_id: int,
    statut: str = Form(...),
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    tache = db.query(Tache).filter(Tache.id == tache_id).first()
    if not tache:
        raise HTTPException(status_code=404)
    tache.statut = statut
    db.commit()
    return RedirectResponse(url=f"/projets/{tache.projet_id}", status_code=302)

@router.post("/delete/{projet_id}")
async def supprimer_projet(
    projet_id: int,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    projet = db.query(Projet).filter(Projet.id == projet_id).first()
    if not projet:
        raise HTTPException(status_code=404, detail="Projet non trouvé")
    
    # Vérifier les droits : créateur ou admin
    if projet.createur_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Vous n'avez pas le droit de supprimer ce projet")
    
    # Supprimer les tâches associées
    db.query(Tache).filter(Tache.projet_id == projet_id).delete()
    db.delete(projet)
    db.commit()
    logging.info(f"Projet {projet_id} supprimé par {user.email}")
    return RedirectResponse(url="/projets", status_code=302)