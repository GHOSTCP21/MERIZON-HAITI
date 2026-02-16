from fastapi import APIRouter, Request, Depends, HTTPException, Form
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Message, User
from app.routes import get_current_active_user
from datetime import datetime
import logging

router = APIRouter(prefix="/chat", tags=["chat"])
templates = Jinja2Templates(directory="templates")

@router.get("/", response_class=HTMLResponse)
async def chat_page(
    request: Request,
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    messages = db.query(Message).order_by(Message.created_at.desc()).limit(50).all()
    messages.reverse()
    return templates.TemplateResponse("chat.html", {"request": request, "user": user, "messages": messages})

@router.get("/messages")
async def get_messages(
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    last_id: int = 0
):
    if not user:
        raise HTTPException(status_code=401)
    query = db.query(Message).order_by(Message.created_at.asc())
    if last_id > 0:
        query = query.filter(Message.id > last_id)
    messages = query.limit(50).all()
    return JSONResponse([
        {
            "id": m.id,
            "sender": m.sender_id,
            "content": m.content,
            "created_at": m.created_at.isoformat()
        } for m in messages
    ])

@router.post("/send")
async def send_message(
    content: str = Form(...),
    user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401)
    if not content.strip():
        raise HTTPException(status_code=400, detail="Message vide")
    message = Message(sender_id=user.id, content=content, created_at=datetime.utcnow())
    db.add(message)
    db.commit()
    logging.info(f"Message de {user.email}: {content[:50]}")
    return RedirectResponse(url="/chat", status_code=302)