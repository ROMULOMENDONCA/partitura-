"""Rotas de autenticação: registro, login, quem sou eu."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.db import get_db
from app.models import User

router = APIRouter()


class AuthIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    is_admin: bool

    class Config:
        from_attributes = True


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: AuthIn, db: Session = Depends(get_db)):
    if len(data.password) < 6:
        raise HTTPException(400, "A senha precisa de 6+ caracteres.")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "E-mail já cadastrado.")
    user = User(email=data.email, hashed_password=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login")
def login(data: AuthIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "E-mail ou senha inválidos.")
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
