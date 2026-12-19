import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jwt import InvalidTokenError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core import limite_login
from app.core.auth import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    hash_password,
    token_revogado,
    verify_password,
    versao_do_token,
)
from app.core.config import settings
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

EMAIL_JA_CADASTRADO = "Email ja cadastrado"


def _tokens(user: Usuario) -> TokenResponse:
    versao = user.token_versao or 0
    return TokenResponse(
        access_token=create_access_token(user.id, versao),
        refresh_token=create_refresh_token(user.id, versao),
    )


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
async def register(data: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = limite_login.ip_do_cliente(request)
    espera = await limite_login.cadastro_por_ip.bloqueado(ip)
    if espera:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitos cadastros a partir deste endereço. Tente de novo mais tarde.",
            headers={"Retry-After": str(espera)},
        )
    await limite_login.cadastro_por_ip.registrar_falha(ip)  # conta toda tentativa de cadastro
    existing = await db.execute(select(Usuario).where(func.lower(Usuario.email) == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=EMAIL_JA_CADASTRADO)
    # bcrypt é lento e síncrono: roda numa thread para não travar o event loop
    senha_hash = await run_in_threadpool(hash_password, data.senha)
    user = Usuario(
        email=data.email, senha_hash=senha_hash, nome=data.nome
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        # Dois cadastros ao mesmo tempo passam pela checagem acima; o índice único decide e o segundo recebe 409.
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=EMAIL_JA_CADASTRADO) from None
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
    if not user or not await run_in_threadpool(verify_password, data.senha, user.senha_hash):
        await limite_login.por_email.registrar_falha(chave_email)
        await limite_login.por_ip.registrar_falha(ip)
        raise HTTPException(status_code=401, detail="Credenciais invalidas")
    await limite_login.por_email.zerar(chave_email)
    return _tokens(user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    invalido = HTTPException(status_code=401, detail="Token invalido")
    try:
        payload = jwt.decode(
            data.refresh_token, settings.SECRET_KEY, algorithms=["HS256"]
        )
        if payload.get("type") != "refresh":
            raise invalido
        user_id = int(payload["sub"])
        versao = versao_do_token(payload)
    except (InvalidTokenError, ValueError, KeyError, TypeError):
        raise invalido from None
    # Só emite token novo para quem ainda existe e não teve os tokens revogados.
    user = (await db.execute(select(Usuario).where(Usuario.id == user_id))).scalar_one_or_none()
    if user is None or token_revogado(user, versao):
        raise invalido
    return _tokens(user)


@router.post("/sair-de-todos", status_code=status.HTTP_204_NO_CONTENT)
async def sair_de_todos(user: Usuario = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Revoga todos os tokens do usuário (access e refresh), em todos os aparelhos."""
    user.token_versao = (user.token_versao or 0) + 1
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
