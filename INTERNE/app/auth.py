from sqlalchemy.orm import Session
from app.models import User
from app.security import verify_password, get_password_hash
from datetime import datetime

def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

def authenticate_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user:
        return False
    if not verify_password(password, user.password_hash):
        return False
    return user

def create_user(db: Session, name: str, email: str, password: str, organisation: str, role: str):
    hashed = get_password_hash(password)
    db_user = User(
        name=name,
        email=email,
        password_hash=hashed,
        organisation=organisation,
        role=role,
        last_login=None,
        active=True
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def update_last_login(db: Session, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.last_login = datetime.utcnow()
        db.commit()