from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.usuario import Usuario

# auto_error=False: sem token a resposta é 401 (não autenticado), e não o 403 padrão do HTTPBearer
security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def create_access_token(user_id: int, versao: int = 0) -> str:
    expire = datetime.now(UTC) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    return jwt.encode(
        {"sub": str(user_id), "exp": expire, "type": "access", "ver": versao},
        settings.SECRET_KEY,
        algorithm="HS256",
    )


def create_refresh_token(user_id: int, versao: int = 0) -> str:
    expire = datetime.now(UTC) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    return jwt.encode(
        {"sub": str(user_id), "exp": expire, "type": "refresh", "ver": versao},
        settings.SECRET_KEY,
        algorithm="HS256",
    )


def versao_do_token(payload: dict) -> int:
    """Versão gravada no token. Tokens emitidos antes do campo existir valem como versão 0."""
    versao = payload.get("ver", 0)
    if not isinstance(versao, int):
        raise ValueError("versão do token inválida")
    return versao


def token_revogado(user: Usuario, versao: int) -> bool:
    """Ao trocar a senha ou sair de todos os aparelhos, a versão do usuário sobe e os tokens antigos param de valer."""
    return versao != (user.token_versao or 0)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Usuario:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Faltou o token (Authorization: Bearer ...)",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(
            credentials.credentials, settings.SECRET_KEY, algorithms=["HS256"]
        )
        # Só o access token abre rotas; o refresh (7 dias) serve apenas em /auth/refresh
        if payload.get("type") != "access":
            raise ValueError("tipo de token errado")
        user_id = int(payload["sub"])
        versao = versao_do_token(payload)
    except (InvalidTokenError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalido"
        ) from None
    result = await db.execute(select(Usuario).where(Usuario.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario nao encontrado"
        )
    if token_revogado(user, versao):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revogado"
        )
    return user


async def get_admin_user(user: Usuario = Depends(get_current_user)) -> Usuario:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a administradores",
        )
    return user
