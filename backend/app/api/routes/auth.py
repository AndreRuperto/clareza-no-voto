from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import limite_login
from app.core.auth import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.core.database import get_db
from app.models.usuario import Usuario
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Usuario).where(func.lower(Usuario.email) == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email ja cadastrado")
    user = Usuario(
        email=data.email, senha_hash=hash_password(data.senha), nome=data.nome
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = limite_login.ip_do_cliente(request)
    chave_email = data.email  # já normalizado no schema
    espera = max(
        await limite_login.por_email.bloqueado(chave_email),
        await limite_login.por_ip.bloqueado(ip),
    )
    if espera:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de login. Tente de novo mais tarde.",
            headers={"Retry-After": str(espera)},
        )
    result = await db.execute(select(Usuario).where(func.lower(Usuario.email) == data.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(data.senha, user.senha_hash):
        await limite_login.por_email.registrar_falha(chave_email)
        await limite_login.por_ip.registrar_falha(ip)
        raise HTTPException(status_code=401, detail="Credenciais invalidas")
    await limite_login.por_email.zerar(chave_email)
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(data: RefreshRequest):
    import jwt
    from jwt import InvalidTokenError

    from app.core.config import settings

    try:
        payload = jwt.decode(
            data.refresh_token, settings.SECRET_KEY, algorithms=["HS256"]
        )
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Token invalido")
        user_id = int(payload["sub"])
    except (InvalidTokenError, ValueError):
        raise HTTPException(status_code=401, detail="Token invalido") from None
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
    )
