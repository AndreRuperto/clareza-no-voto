# Clareza no Voto — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a responsive web platform that aggregates Brazilian federal politician data (deputies, senators, president) into an accessible citizen-facing experience with profiles, rankings, activity feeds, promise tracking, and impact indicators.

**Architecture:** Next.js 14+ frontend (TypeScript, Tailwind, shadcn/ui) with FastAPI backend (SQLAlchemy, Alembic, Celery). PostgreSQL for persistence, Redis for caching and Celery broker. External data pulled from Camara, Senado, TSE, and IBGE APIs via scheduled workers.

**Tech Stack:** Next.js 14+, TypeScript, Tailwind CSS, shadcn/ui, FastAPI, SQLAlchemy, Alembic, Celery, PostgreSQL, Redis, JWT, OAuth2

---

## Task 1: Project Scaffolding and Git Init

**Files:**
- Create: `.gitignore`
- Create: `.env.example`
- Create: `docker-compose.yml`
- Create: `backend/pyproject.toml`
- Create: `backend/requirements.txt`
- Create: `frontend/` (via create-next-app)

**Step 1: Initialize git repository**

```bash
cd d:/Projetos/Ativos/clareza-no-voto
git init
```

**Step 2: Create .gitignore**

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
dist/
.venv/
venv/
env/

# Node
node_modules/
.next/
out/

# Environment
.env
.env.local
.env.production

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db

# Celery
celerybeat-schedule

# Coverage
htmlcov/
.coverage
coverage.xml
```

**Step 3: Create .env.example**

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/clareza_no_voto

# Redis
REDIS_URL=redis://localhost:6379/0

# Auth
SECRET_KEY=change-me-to-a-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# OAuth
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=

# External APIs
CAMARA_API_BASE_URL=https://dadosabertos.camara.leg.br/api/v2
SENADO_API_BASE_URL=https://legis.senado.leg.br/dadosabertos

# Frontend
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**Step 4: Create docker-compose.yml**

```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: clareza_no_voto
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  backend:
    build: ./backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - ./backend:/app
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db
      - redis

  worker:
    build: ./backend
    command: celery -A app.workers.celery_app worker --loglevel=info
    volumes:
      - ./backend:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis

  beat:
    build: ./backend
    command: celery -A app.workers.celery_app beat --loglevel=info
    volumes:
      - ./backend:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis

volumes:
  pgdata:
```

**Step 5: Scaffold backend with pyproject.toml**

```toml
[project]
name = "clareza-no-voto-backend"
version = "0.1.0"
description = "Backend API for Clareza no Voto"
requires-python = ">=3.11"

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

**Step 6: Create backend/requirements.txt**

```txt
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy[asyncio]==2.0.35
asyncpg==0.30.0
alembic==1.13.0
pydantic[email]==2.9.0
pydantic-settings==2.5.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9
httpx==0.27.0
celery[redis]==5.4.0
redis==5.1.0
pytest==8.3.0
pytest-asyncio==0.24.0
pytest-httpx==0.32.0
```

**Step 7: Create backend directory structure**

```bash
mkdir -p backend/app/{api/routes,models,schemas,services,workers,core}
mkdir -p backend/tests
touch backend/app/__init__.py
touch backend/app/api/__init__.py
touch backend/app/api/routes/__init__.py
touch backend/app/models/__init__.py
touch backend/app/schemas/__init__.py
touch backend/app/services/__init__.py
touch backend/app/workers/__init__.py
touch backend/app/core/__init__.py
touch backend/tests/__init__.py
```

**Step 8: Create backend/Dockerfile**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Step 9: Scaffold Next.js frontend**

```bash
cd d:/Projetos/Ativos/clareza-no-voto
npx create-next-app@latest frontend --typescript --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm
```

**Step 10: Install shadcn/ui in frontend**

```bash
cd frontend
npx shadcn@latest init -d
```

**Step 11: Commit**

```bash
git add .
git commit -m "chore: scaffold project with backend (FastAPI) and frontend (Next.js)"
```

---

## Task 2: Backend Core — Config, Database Connection, and Health Check

**Files:**
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/database.py`
- Create: `backend/app/core/redis.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/test_health.py`

**Step 1: Write failing test for health endpoint**

```python
# backend/tests/test_health.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
```

**Step 2: Run test to verify it fails**

```bash
cd backend
python -m pytest tests/test_health.py -v
```

Expected: FAIL — `app.main` does not exist yet.

**Step 3: Create config**

```python
# backend/app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/clareza_no_voto"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CAMARA_API_BASE_URL: str = "https://dadosabertos.camara.leg.br/api/v2"
    SENADO_API_BASE_URL: str = "https://legis.senado.leg.br/dadosabertos"

    class Config:
        env_file = ".env"

settings = Settings()
```

**Step 4: Create database connection**

```python
# backend/app/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with async_session() as session:
        yield session
```

**Step 5: Create Redis connection**

```python
# backend/app/core/redis.py
import redis.asyncio as redis
from app.core.config import settings

redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

async def get_redis():
    return redis_client
```

**Step 6: Create FastAPI main app with health endpoint**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Clareza no Voto API",
    description="API para transparencia politica brasileira",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

**Step 7: Run test to verify it passes**

```bash
cd backend
python -m pytest tests/test_health.py -v
```

Expected: PASS

**Step 8: Commit**

```bash
git add backend/app/core/ backend/app/main.py backend/tests/test_health.py
git commit -m "feat: add backend core config, database, redis, and health endpoint"
```

---

## Task 3: Database Models and Migrations

**Files:**
- Create: `backend/app/models/politico.py`
- Create: `backend/app/models/votacao.py`
- Create: `backend/app/models/gasto.py`
- Create: `backend/app/models/presenca.py`
- Create: `backend/app/models/promessa.py`
- Create: `backend/app/models/indicador.py`
- Create: `backend/app/models/etica.py`
- Create: `backend/app/models/usuario.py`
- Create: `backend/tests/test_models.py`
- Modify: `backend/app/models/__init__.py`

**Step 1: Write failing test for Politico model**

```python
# backend/tests/test_models.py
from app.models.politico import Politico
from app.models.votacao import Votacao, VotoPolitico
from app.models.gasto import Gasto
from app.models.presenca import Presenca
from app.models.promessa import Promessa
from app.models.indicador import IndicadorImpacto
from app.models.etica import ApontamentoEtico
from app.models.usuario import Usuario

def test_politico_model_exists():
    p = Politico(nome="Test", cargo_atual="deputado", partido="PT", estado="SP")
    assert p.nome == "Test"
    assert p.cargo_atual == "deputado"

def test_usuario_model_exists():
    u = Usuario(email="test@test.com", nome="Test User")
    assert u.email == "test@test.com"
```

**Step 2: Run test to verify it fails**

```bash
cd backend
python -m pytest tests/test_models.py -v
```

Expected: FAIL — modules don't exist.

**Step 3: Create Politico model**

```python
# backend/app/models/politico.py
from sqlalchemy import Column, Integer, String, Date
from app.core.database import Base

class Politico(Base):
    __tablename__ = "politicos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(255), nullable=False, index=True)
    nome_social = Column(String(255), nullable=True)
    foto_url = Column(String(500), nullable=True)
    data_nascimento = Column(Date, nullable=True)
    cpf = Column(String(14), nullable=True, unique=True)
    cargo_atual = Column(String(50), nullable=False)  # deputado, senador, presidente
    partido = Column(String(50), nullable=True)
    estado = Column(String(2), nullable=True)
    legislatura = Column(Integer, nullable=True)
    data_inicio_mandato = Column(Date, nullable=True)
    data_fim_mandato = Column(Date, nullable=True)
    id_externo_camara = Column(String(50), nullable=True, unique=True)
    id_externo_senado = Column(String(50), nullable=True, unique=True)
    id_externo_tse = Column(String(50), nullable=True, unique=True)
```

**Step 4: Create Votacao and VotoPolitico models**

```python
# backend/app/models/votacao.py
from sqlalchemy import Column, Integer, String, Date, ForeignKey, Text
from app.core.database import Base

class Votacao(Base):
    __tablename__ = "votacoes"

    id = Column(Integer, primary_key=True, index=True)
    proposicao_id = Column(String(100), nullable=True)
    data = Column(Date, nullable=False)
    descricao = Column(Text, nullable=True)
    resumo_simples = Column(Text, nullable=True)
    resultado = Column(String(50), nullable=True)  # aprovado, rejeitado
    casa = Column(String(20), nullable=False)  # camara, senado

class VotoPolitico(Base):
    __tablename__ = "votos_politicos"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    votacao_id = Column(Integer, ForeignKey("votacoes.id"), nullable=False, index=True)
    voto = Column(String(20), nullable=False)  # sim, nao, abstencao, ausente
```

**Step 5: Create Gasto model**

```python
# backend/app/models/gasto.py
from sqlalchemy import Column, Integer, String, Date, Float, Boolean, ForeignKey, Text
from app.core.database import Base

class Gasto(Base):
    __tablename__ = "gastos"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    data = Column(Date, nullable=False)
    valor = Column(Float, nullable=False)
    categoria = Column(String(100), nullable=True)
    fornecedor = Column(String(255), nullable=True)
    cnpj_fornecedor = Column(String(20), nullable=True)
    documento_url = Column(Text, nullable=True)
    flag_atipico = Column(Boolean, default=False)
```

**Step 6: Create Presenca model**

```python
# backend/app/models/presenca.py
from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey, Text
from app.core.database import Base

class Presenca(Base):
    __tablename__ = "presencas"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    sessao_id = Column(String(100), nullable=True)
    data = Column(Date, nullable=False)
    presente = Column(Boolean, nullable=False)
    justificativa = Column(Text, nullable=True)
```

**Step 7: Create Promessa model**

```python
# backend/app/models/promessa.py
from sqlalchemy import Column, Integer, String, Date, ForeignKey, Text
from app.core.database import Base

class Promessa(Base):
    __tablename__ = "promessas"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    texto = Column(Text, nullable=False)
    categoria = Column(String(100), nullable=True)  # saude, educacao, economia, seguranca
    fonte_url = Column(Text, nullable=True)
    data_promessa = Column(Date, nullable=True)
    status = Column(String(50), default="impossivel_avaliar")  # cumprida, em_andamento, descumprida, impossivel_avaliar
    verificado_por = Column(String(255), nullable=True)
    data_verificacao = Column(Date, nullable=True)
```

**Step 8: Create IndicadorImpacto model**

```python
# backend/app/models/indicador.py
from sqlalchemy import Column, Integer, String, Float
from app.core.database import Base

class IndicadorImpacto(Base):
    __tablename__ = "indicadores_impacto"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)  # IDEB, IDH, leitos_SUS, PIB_per_capita
    valor = Column(Float, nullable=False)
    ano = Column(Integer, nullable=False)
    uf = Column(String(2), nullable=True)
    municipio = Column(String(255), nullable=True)
    fonte = Column(String(255), nullable=True)
```

**Step 9: Create ApontamentoEtico model**

```python
# backend/app/models/etica.py
from sqlalchemy import Column, Integer, String, Date, ForeignKey, Text
from app.core.database import Base

class ApontamentoEtico(Base):
    __tablename__ = "apontamentos_eticos"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    tipo = Column(String(50), nullable=False)  # processo, investigacao, condenacao, absolvicao
    descricao = Column(Text, nullable=True)
    fonte_url = Column(Text, nullable=True)
    data = Column(Date, nullable=True)
    status = Column(String(50), default="em_andamento")  # em_andamento, concluido
    verificado_por = Column(String(255), nullable=True)
    data_verificacao = Column(Date, nullable=True)
```

**Step 10: Create Usuario model**

```python
# backend/app/models/usuario.py
from sqlalchemy import Column, Integer, String, Table, ForeignKey
from app.core.database import Base

usuario_politico_seguido = Table(
    "usuario_politico_seguido",
    Base.metadata,
    Column("usuario_id", Integer, ForeignKey("usuarios.id"), primary_key=True),
    Column("politico_id", Integer, ForeignKey("politicos.id"), primary_key=True),
)

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    senha_hash = Column(String(255), nullable=True)
    nome = Column(String(255), nullable=True)
    provider_social = Column(String(50), nullable=True)  # google, github, apple
```

**Step 11: Update models __init__.py to export all models**

```python
# backend/app/models/__init__.py
from app.models.politico import Politico
from app.models.votacao import Votacao, VotoPolitico
from app.models.gasto import Gasto
from app.models.presenca import Presenca
from app.models.promessa import Promessa
from app.models.indicador import IndicadorImpacto
from app.models.etica import ApontamentoEtico
from app.models.usuario import Usuario, usuario_politico_seguido

__all__ = [
    "Politico", "Votacao", "VotoPolitico", "Gasto",
    "Presenca", "Promessa", "IndicadorImpacto",
    "ApontamentoEtico", "Usuario", "usuario_politico_seguido",
]
```

**Step 12: Run test to verify it passes**

```bash
cd backend
python -m pytest tests/test_models.py -v
```

Expected: PASS

**Step 13: Initialize Alembic and create initial migration**

```bash
cd backend
alembic init alembic
```

Edit `backend/alembic/env.py` to use async engine and import models:
- Set `target_metadata = Base.metadata`
- Import `from app.core.database import Base`
- Import `from app.models import *`
- Configure async engine from `settings.DATABASE_URL`

```bash
alembic revision --autogenerate -m "initial models"
alembic upgrade head
```

**Step 14: Commit**

```bash
git add backend/app/models/ backend/alembic/ backend/alembic.ini backend/tests/test_models.py
git commit -m "feat: add all database models and initial Alembic migration"
```

---

## Task 4: Authentication System (JWT + Email/Password)

**Files:**
- Create: `backend/app/core/auth.py`
- Create: `backend/app/schemas/auth.py`
- Create: `backend/app/api/routes/auth.py`
- Create: `backend/tests/test_auth.py`
- Modify: `backend/app/main.py` (register router)

**Step 1: Write failing tests for auth**

```python
# backend/tests/test_auth.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_register_user():
    response = client.post("/auth/register", json={
        "email": "test@example.com",
        "senha": "securepassword123",
        "nome": "Test User"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data

def test_login_user():
    # Register first
    client.post("/auth/register", json={
        "email": "login@example.com",
        "senha": "securepassword123",
        "nome": "Login User"
    })
    # Then login
    response = client.post("/auth/login", json={
        "email": "login@example.com",
        "senha": "securepassword123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data

def test_login_wrong_password():
    response = client.post("/auth/login", json={
        "email": "login@example.com",
        "senha": "wrongpassword"
    })
    assert response.status_code == 401
```

**Step 2: Run test to verify it fails**

```bash
cd backend
python -m pytest tests/test_auth.py -v
```

Expected: FAIL

**Step 3: Create auth schemas**

```python
# backend/app/schemas/auth.py
from pydantic import BaseModel, EmailStr

class RegisterRequest(BaseModel):
    email: EmailStr
    senha: str
    nome: str

class LoginRequest(BaseModel):
    email: EmailStr
    senha: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: int
    email: str
    nome: str | None

    class Config:
        from_attributes = True
```

**Step 4: Create auth utilities**

```python
# backend/app/core/auth.py
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.core.database import get_db
from app.models.usuario import Usuario

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expire}, settings.SECRET_KEY, algorithm="HS256")

def create_refresh_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return jwt.encode({"sub": str(user_id), "exp": expire, "type": "refresh"}, settings.SECRET_KEY, algorithm="HS256")

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Usuario:
    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=["HS256"])
        user_id = int(payload["sub"])
    except (JWTError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token invalido")
    result = await db.execute(select(Usuario).where(Usuario.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario nao encontrado")
    return user
```

**Step 5: Create auth routes**

```python
# backend/app/api/routes/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.auth import hash_password, verify_password, create_access_token, create_refresh_token
from app.models.usuario import Usuario
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Usuario).where(Usuario.email == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email ja cadastrado")
    user = Usuario(email=data.email, senha_hash=hash_password(data.senha), nome=data.nome)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Usuario).where(Usuario.email == data.email))
    user = result.scalar_one_or_none()
    if not user or not verify_password(data.senha, user.senha_hash):
        raise HTTPException(status_code=401, detail="Credenciais invalidas")
    return TokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(token: str, db: AsyncSession = Depends(get_db)):
    from jose import jwt, JWTError
    from app.core.config import settings
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Token invalido")
        user_id = int(payload["sub"])
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="Token invalido")
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
    )
```

**Step 6: Register auth router in main.py**

Add to `backend/app/main.py`:
```python
from app.api.routes.auth import router as auth_router
app.include_router(auth_router)
```

**Step 7: Run tests (requires test database setup — use SQLite for tests or mock)**

```bash
cd backend
python -m pytest tests/test_auth.py -v
```

Expected: PASS

**Step 8: Commit**

```bash
git add backend/app/core/auth.py backend/app/schemas/auth.py backend/app/api/routes/auth.py backend/tests/test_auth.py backend/app/main.py
git commit -m "feat: add JWT authentication with register, login, and refresh"
```

---

## Task 5: Politicos API — CRUD and Search

**Files:**
- Create: `backend/app/schemas/politico.py`
- Create: `backend/app/services/politico_service.py`
- Create: `backend/app/api/routes/politicos.py`
- Create: `backend/tests/test_politicos.py`
- Modify: `backend/app/main.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_politicos.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_list_politicos():
    response = client.get("/politicos")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_search_politicos_by_name():
    response = client.get("/busca?q=test")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

**Step 2: Run test to verify it fails**

```bash
python -m pytest tests/test_politicos.py -v
```

**Step 3: Create politico schemas**

```python
# backend/app/schemas/politico.py
from pydantic import BaseModel
from datetime import date

class PoliticoBase(BaseModel):
    nome: str
    nome_social: str | None = None
    foto_url: str | None = None
    cargo_atual: str
    partido: str | None = None
    estado: str | None = None

class PoliticoResponse(PoliticoBase):
    id: int
    legislatura: int | None = None
    data_inicio_mandato: date | None = None
    data_fim_mandato: date | None = None

    class Config:
        from_attributes = True

class PoliticoDetail(PoliticoResponse):
    data_nascimento: date | None = None
    id_externo_camara: str | None = None
    id_externo_senado: str | None = None
    id_externo_tse: str | None = None

class PoliticoFilters(BaseModel):
    cargo: str | None = None
    partido: str | None = None
    estado: str | None = None
    nome: str | None = None
    page: int = 1
    per_page: int = 20
```

**Step 4: Create politico service**

```python
# backend/app/services/politico_service.py
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.politico import Politico

async def list_politicos(
    db: AsyncSession,
    cargo: str | None = None,
    partido: str | None = None,
    estado: str | None = None,
    nome: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> list[Politico]:
    query = select(Politico)
    if cargo:
        query = query.where(Politico.cargo_atual == cargo)
    if partido:
        query = query.where(Politico.partido == partido)
    if estado:
        query = query.where(Politico.estado == estado)
    if nome:
        query = query.where(Politico.nome.ilike(f"%{nome}%"))
    query = query.offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    return result.scalars().all()

async def get_politico(db: AsyncSession, politico_id: int) -> Politico | None:
    result = await db.execute(select(Politico).where(Politico.id == politico_id))
    return result.scalar_one_or_none()

async def search_politicos(db: AsyncSession, query: str) -> list[Politico]:
    stmt = select(Politico).where(Politico.nome.ilike(f"%{query}%")).limit(20)
    result = await db.execute(stmt)
    return result.scalars().all()
```

**Step 5: Create politicos routes**

```python
# backend/app/api/routes/politicos.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.politico_service import list_politicos, get_politico, search_politicos
from app.schemas.politico import PoliticoResponse, PoliticoDetail

router = APIRouter(tags=["politicos"])

@router.get("/politicos", response_model=list[PoliticoResponse])
async def get_politicos(
    cargo: str | None = None,
    partido: str | None = None,
    estado: str | None = None,
    nome: str | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    return await list_politicos(db, cargo, partido, estado, nome, page, per_page)

@router.get("/politicos/{politico_id}", response_model=PoliticoDetail)
async def get_politico_detail(politico_id: int, db: AsyncSession = Depends(get_db)):
    politico = await get_politico(db, politico_id)
    if not politico:
        raise HTTPException(status_code=404, detail="Politico nao encontrado")
    return politico

@router.get("/busca", response_model=list[PoliticoResponse])
async def busca_publica(q: str = Query(..., min_length=2), db: AsyncSession = Depends(get_db)):
    return await search_politicos(db, q)
```

**Step 6: Register router in main.py**

```python
from app.api.routes.politicos import router as politicos_router
app.include_router(politicos_router)
```

**Step 7: Run tests**

```bash
python -m pytest tests/test_politicos.py -v
```

Expected: PASS

**Step 8: Commit**

```bash
git add backend/app/schemas/politico.py backend/app/services/politico_service.py backend/app/api/routes/politicos.py backend/tests/test_politicos.py backend/app/main.py
git commit -m "feat: add politicos API with listing, detail, and search"
```

---

## Task 6: Politico Sub-Resources API (Votacoes, Gastos, Presenca, Promessas, Etica, Indicadores)

**Files:**
- Create: `backend/app/schemas/votacao.py`
- Create: `backend/app/schemas/gasto.py`
- Create: `backend/app/schemas/presenca.py`
- Create: `backend/app/schemas/promessa.py`
- Create: `backend/app/schemas/indicador.py`
- Create: `backend/app/schemas/etica.py`
- Create: `backend/app/services/politico_detail_service.py`
- Modify: `backend/app/api/routes/politicos.py` (add sub-resource endpoints)
- Create: `backend/tests/test_politico_detail.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_politico_detail.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_politico_votacoes():
    response = client.get("/politicos/1/votacoes")
    assert response.status_code in [200, 404]

def test_get_politico_gastos():
    response = client.get("/politicos/1/gastos")
    assert response.status_code in [200, 404]

def test_get_politico_presenca():
    response = client.get("/politicos/1/presenca")
    assert response.status_code in [200, 404]

def test_get_politico_promessas():
    response = client.get("/politicos/1/promessas")
    assert response.status_code in [200, 404]

def test_get_politico_etica():
    response = client.get("/politicos/1/etica")
    assert response.status_code in [200, 404]

def test_get_politico_indicadores():
    response = client.get("/politicos/1/indicadores")
    assert response.status_code in [200, 404]
```

**Step 2: Create all sub-resource schemas**

Each schema file follows the same pattern — Pydantic BaseModel with `from_attributes = True` matching the SQLAlchemy model fields.

**Step 3: Create politico_detail_service.py**

Service with functions: `get_votacoes(db, politico_id)`, `get_gastos(db, politico_id, categoria, data_inicio, data_fim)`, `get_presenca(db, politico_id)`, `get_promessas(db, politico_id)`, `get_etica(db, politico_id)`, `get_indicadores(db, politico_id)` — each queries the respective table filtered by `politico_id` (or by `uf` for indicadores).

**Step 4: Add sub-resource routes to politicos.py**

```python
@router.get("/politicos/{politico_id}/votacoes")
@router.get("/politicos/{politico_id}/gastos")
@router.get("/politicos/{politico_id}/presenca")
@router.get("/politicos/{politico_id}/promessas")
@router.get("/politicos/{politico_id}/etica")
@router.get("/politicos/{politico_id}/indicadores")
```

**Step 5: Run tests**

```bash
python -m pytest tests/test_politico_detail.py -v
```

**Step 6: Commit**

```bash
git commit -m "feat: add politico sub-resource endpoints (votacoes, gastos, presenca, promessas, etica, indicadores)"
```

---

## Task 7: Rankings and Destaques API

**Files:**
- Create: `backend/app/services/ranking_service.py`
- Create: `backend/app/api/routes/rankings.py`
- Create: `backend/tests/test_rankings.py`
- Modify: `backend/app/main.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_rankings.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_ranking_gastos():
    response = client.get("/rankings/gastos")
    assert response.status_code == 200

def test_ranking_presenca():
    response = client.get("/rankings/presenca")
    assert response.status_code == 200

def test_destaques():
    response = client.get("/destaques")
    assert response.status_code == 200
```

**Step 2: Create ranking_service.py**

Queries with aggregations:
- `top_gastadores(db, limit, casa, uf, periodo)` — `SELECT politico_id, SUM(valor) ... GROUP BY ... ORDER BY total DESC`
- `ranking_presenca(db, limit, casa)` — percentage of sessions attended
- `get_destaques(db)` — returns top gastador, mais faltoso, votacao recente polemico

**Step 3: Create rankings routes**

```python
@router.get("/rankings/gastos")
@router.get("/rankings/presenca")
@router.get("/rankings/alinhamento")
@router.get("/destaques")
```

**Step 4: Run tests, commit**

```bash
git commit -m "feat: add rankings and destaques public endpoints"
```

---

## Task 8: Feed and Follow System

**Files:**
- Create: `backend/app/services/feed_service.py`
- Create: `backend/app/api/routes/feed.py`
- Create: `backend/tests/test_feed.py`
- Modify: `backend/app/main.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_feed.py
# Tests for GET /feed (requires auth), POST /seguir/{id}, DELETE /seguir/{id}
```

**Step 2: Create feed_service.py**

- `follow_politico(db, user_id, politico_id)` — inserts into `usuario_politico_seguido`
- `unfollow_politico(db, user_id, politico_id)` — deletes from `usuario_politico_seguido`
- `get_feed(db, user_id, page, per_page)` — union query of recent votacoes, gastos for followed politicos, ordered by date desc

**Step 3: Create feed routes (all require auth via `get_current_user`)**

```python
@router.get("/feed")
@router.post("/seguir/{politico_id}")
@router.delete("/seguir/{politico_id}")
```

**Step 4: Run tests, commit**

```bash
git commit -m "feat: add feed and follow/unfollow system"
```

---

## Task 9: Admin / Curadoria API

**Files:**
- Create: `backend/app/api/routes/admin.py`
- Create: `backend/tests/test_admin.py`
- Modify: `backend/app/main.py`

**Step 1: Write failing tests for admin endpoints**

**Step 2: Create admin routes (require auth + admin role check)**

```python
@router.post("/admin/promessas")  # create/update promessa
@router.put("/admin/promessas/{id}")
@router.post("/admin/etica")  # create/update apontamento
@router.put("/admin/etica/{id}")
```

**Step 3: Add `is_admin` field to Usuario model, migration**

**Step 4: Run tests, commit**

```bash
git commit -m "feat: add admin/curadoria endpoints for promessas and etica"
```

---

## Task 10: Workers — Camara dos Deputados Sync

**Files:**
- Create: `backend/app/workers/celery_app.py`
- Create: `backend/app/workers/sync_camara.py`
- Create: `backend/tests/test_sync_camara.py`

**Step 1: Write failing test**

```python
# backend/tests/test_sync_camara.py
import pytest
from unittest.mock import AsyncMock, patch
from app.workers.sync_camara import fetch_deputados, parse_deputado

def test_parse_deputado():
    raw = {
        "id": 204554,
        "nome": "DEPUTADO TESTE",
        "siglaPartido": "PT",
        "siglaUf": "SP",
        "urlFoto": "https://example.com/foto.jpg",
    }
    result = parse_deputado(raw)
    assert result["nome"] == "DEPUTADO TESTE"
    assert result["partido"] == "PT"
    assert result["estado"] == "SP"
    assert result["cargo_atual"] == "deputado"
    assert result["id_externo_camara"] == "204554"
```

**Step 2: Create Celery app**

```python
# backend/app/workers/celery_app.py
from celery import Celery
from app.core.config import settings

celery_app = Celery("clareza", broker=settings.REDIS_URL)

celery_app.conf.beat_schedule = {
    "sync-camara-daily": {
        "task": "app.workers.sync_camara.sync_deputados",
        "schedule": 86400.0,  # daily
    },
    "sync-senado-daily": {
        "task": "app.workers.sync_senado.sync_senadores",
        "schedule": 86400.0,
    },
}
```

**Step 3: Create sync_camara.py**

```python
# backend/app/workers/sync_camara.py
import httpx
from app.workers.celery_app import celery_app
from app.core.config import settings

def parse_deputado(raw: dict) -> dict:
    return {
        "nome": raw["nome"],
        "partido": raw.get("siglaPartido"),
        "estado": raw.get("siglaUf"),
        "foto_url": raw.get("urlFoto"),
        "cargo_atual": "deputado",
        "id_externo_camara": str(raw["id"]),
    }

async def fetch_deputados() -> list[dict]:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{settings.CAMARA_API_BASE_URL}/deputados", params={"itens": 100, "ordem": "ASC", "ordenarPor": "nome"})
        response.raise_for_status()
        data = response.json()
        return [parse_deputado(d) for d in data["dados"]]

@celery_app.task
def sync_deputados():
    """Sync all deputados from Camara API into database."""
    import asyncio
    asyncio.run(_sync_deputados())

async def _sync_deputados():
    from app.core.database import async_session
    from app.models.politico import Politico
    from sqlalchemy import select

    deputados = await fetch_deputados()
    async with async_session() as db:
        for dep in deputados:
            result = await db.execute(
                select(Politico).where(Politico.id_externo_camara == dep["id_externo_camara"])
            )
            existing = result.scalar_one_or_none()
            if existing:
                for key, value in dep.items():
                    setattr(existing, key, value)
            else:
                db.add(Politico(**dep))
        await db.commit()
```

**Step 4: Run test, commit**

```bash
git commit -m "feat: add Celery worker for Camara dos Deputados sync"
```

---

## Task 11: Workers — Senado Sync

**Files:**
- Create: `backend/app/workers/sync_senado.py`
- Create: `backend/tests/test_sync_senado.py`

Same pattern as Task 10 but using Senado API (`legis.senado.leg.br/dadosabertos/senador/lista/atual`). Parse response XML/JSON into Politico records with `cargo_atual="senador"`.

**Commit:**
```bash
git commit -m "feat: add Celery worker for Senado sync"
```

---

## Task 12: Workers — Gastos and Votacoes Sync

**Files:**
- Create: `backend/app/workers/sync_gastos.py`
- Create: `backend/app/workers/sync_votacoes.py`
- Create: `backend/tests/test_sync_gastos.py`
- Create: `backend/tests/test_sync_votacoes.py`

**sync_gastos:** Fetches CEAP data from Camara API per deputado, saves to `gastos` table.

**sync_votacoes:** Fetches votacoes from Camara and Senado APIs, saves `Votacao` and `VotoPolitico` records.

**Commit:**
```bash
git commit -m "feat: add workers for gastos and votacoes sync"
```

---

## Task 13: Frontend — Landing Page

**Files:**
- Create: `frontend/src/app/page.tsx` (landing)
- Create: `frontend/src/components/hero.tsx`
- Create: `frontend/src/components/destaques.tsx`
- Create: `frontend/src/components/como-funciona.tsx`
- Create: `frontend/src/components/preview-perfil.tsx`
- Create: `frontend/src/components/footer.tsx`
- Create: `frontend/src/lib/api.ts`

**Step 1: Create API client**

```typescript
// frontend/src/lib/api.ts
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function fetchDestaques() {
  const res = await fetch(`${API_URL}/destaques`);
  return res.json();
}

export async function searchPoliticos(query: string) {
  const res = await fetch(`${API_URL}/busca?q=${encodeURIComponent(query)}`);
  return res.json();
}
```

**Step 2: Build Hero component with search bar**

```tsx
// frontend/src/components/hero.tsx
"use client";
import { useState } from "react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

export function Hero() {
  const [query, setQuery] = useState("");
  return (
    <section className="flex flex-col items-center justify-center min-h-[60vh] bg-gradient-to-b from-blue-900 to-blue-700 text-white px-4">
      <h1 className="text-4xl md:text-6xl font-bold text-center mb-4">
        Saiba o que seus politicos realmente fazem
      </h1>
      <p className="text-lg md:text-xl text-blue-100 mb-8 text-center max-w-2xl">
        Votacoes, gastos, promessas e impacto real — tudo num so lugar, em linguagem que voce entende.
      </p>
      <div className="flex w-full max-w-md gap-2">
        <Input
          placeholder="Buscar politico por nome..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="bg-white text-black"
        />
        <Button variant="secondary">Buscar</Button>
      </div>
    </section>
  );
}
```

**Step 3: Build remaining components (Destaques, ComoFunciona, PreviewPerfil, Footer)**

**Step 4: Compose landing page**

```tsx
// frontend/src/app/page.tsx
import { Hero } from "@/components/hero";
import { Destaques } from "@/components/destaques";
import { ComoFunciona } from "@/components/como-funciona";
import { PreviewPerfil } from "@/components/preview-perfil";
import { Footer } from "@/components/footer";

export default function Home() {
  return (
    <main>
      <Hero />
      <Destaques />
      <ComoFunciona />
      <PreviewPerfil />
      <Footer />
    </main>
  );
}
```

**Step 5: Run dev server and verify visually**

```bash
cd frontend
npm run dev
```

**Step 6: Commit**

```bash
git commit -m "feat: add landing page with hero, destaques, and search"
```

---

## Task 14: Frontend — Auth Pages (Login/Register)

**Files:**
- Create: `frontend/src/app/login/page.tsx`
- Create: `frontend/src/app/register/page.tsx`
- Create: `frontend/src/lib/auth.ts` (auth context/hooks)
- Create: `frontend/src/components/auth-form.tsx`

**Step 1: Create auth utilities (token storage, login/register API calls)**

**Step 2: Build login page with email/senha form + social login buttons**

**Step 3: Build register page with nome/email/senha form**

**Step 4: Create auth context provider (stores JWT, provides `user` and `logout`)**

**Step 5: Commit**

```bash
git commit -m "feat: add login and register pages with JWT auth"
```

---

## Task 15: Frontend — Dashboard (authenticated)

**Files:**
- Create: `frontend/src/app/dashboard/page.tsx`
- Create: `frontend/src/components/ranking-card.tsx`
- Create: `frontend/src/components/ranking-table.tsx`
- Create: `frontend/src/components/filters.tsx`

**Step 1: Build dashboard layout with auth guard (redirect to login if not authenticated)**

**Step 2: Create RankingCard component (top gastador, mais faltoso, etc.)**

**Step 3: Create RankingTable with sortable columns and pagination**

**Step 4: Add filters (estado, partido, casa, periodo) using shadcn/ui Select components**

**Step 5: Commit**

```bash
git commit -m "feat: add authenticated dashboard with rankings and filters"
```

---

## Task 16: Frontend — Perfil do Politico

**Files:**
- Create: `frontend/src/app/politico/[id]/page.tsx`
- Create: `frontend/src/components/perfil-header.tsx`
- Create: `frontend/src/components/tab-votacoes.tsx`
- Create: `frontend/src/components/tab-gastos.tsx`
- Create: `frontend/src/components/tab-presenca.tsx`
- Create: `frontend/src/components/tab-promessas.tsx`
- Create: `frontend/src/components/tab-impacto.tsx`
- Create: `frontend/src/components/tab-etica.tsx`

**Step 1: Build perfil-header (foto, nome, partido, estado, botao "Seguir")**

**Step 2: Build tabbed interface using shadcn/ui Tabs**

**Step 3: Build each tab component fetching its respective API endpoint**

**Step 4: Add simple charts (bar chart for gastos by category, line chart for presenca over time) using recharts or chart.js**

**Step 5: Commit**

```bash
git commit -m "feat: add politico profile page with all tabs"
```

---

## Task 17: Frontend — Feed de Atividades

**Files:**
- Create: `frontend/src/app/feed/page.tsx`
- Create: `frontend/src/components/feed-item.tsx`
- Create: `frontend/src/components/feed-filters.tsx`

**Step 1: Build feed page with infinite scroll or pagination**

**Step 2: Create FeedItem component (icon by type, politico name, description, date, source link)**

**Step 3: Add filter by activity type (votacao, gasto, declaracao)**

**Step 4: Commit**

```bash
git commit -m "feat: add activity feed for followed politicos"
```

---

## Task 18: Frontend — Navigation and Layout

**Files:**
- Create: `frontend/src/components/navbar.tsx`
- Create: `frontend/src/app/dashboard/layout.tsx`

**Step 1: Build responsive navbar (logo, links: Dashboard/Feed/Buscar, user menu with logout)**

**Step 2: Create authenticated layout wrapper that includes navbar**

**Step 3: Ensure mobile responsiveness (hamburger menu on small screens)**

**Step 4: Commit**

```bash
git commit -m "feat: add responsive navbar and authenticated layout"
```

---

## Task 19: Integration Testing and Polish

**Files:**
- Create: `backend/tests/conftest.py` (test database fixtures)
- Modify: various test files

**Step 1: Set up test database (SQLite in-memory or test PostgreSQL)**

Create `conftest.py` with:
- Async test client fixture
- Test database session fixture
- User factory fixture
- Politico factory fixture

**Step 2: Run full test suite**

```bash
cd backend
python -m pytest tests/ -v --tb=short
```

**Step 3: Fix any failing tests**

**Step 4: Frontend build check**

```bash
cd frontend
npm run build
```

**Step 5: Commit**

```bash
git commit -m "test: add integration test fixtures and verify full test suite"
```

---

## Task 20: Production Config and Deploy Prep

**Files:**
- Create: `backend/.env.production.example`
- Modify: `backend/app/core/config.py` (CORS origins from env)
- Create: `frontend/.env.production.example`
- Modify: `docker-compose.yml` (production overrides)

**Step 1: Update CORS to accept production frontend URL from env var**

**Step 2: Create production env examples (without secrets)**

**Step 3: Create Procfile or railway.toml for Railway deploy**

```toml
# backend/railway.toml
[build]
builder = "DOCKERFILE"
dockerfilePath = "Dockerfile"

[deploy]
startCommand = "uvicorn app.main:app --host 0.0.0.0 --port $PORT"
```

**Step 4: Final commit**

```bash
git commit -m "chore: add production config and Railway deploy setup"
```

---

## Summary

| Task | Description | Dependencies |
|------|-------------|--------------|
| 1 | Project scaffolding, git, docker | None |
| 2 | Backend core (config, db, redis, health) | 1 |
| 3 | Database models + Alembic migrations | 2 |
| 4 | Auth system (JWT, register, login) | 3 |
| 5 | Politicos API (CRUD, search) | 3 |
| 6 | Politico sub-resources (votacoes, gastos...) | 5 |
| 7 | Rankings and destaques API | 6 |
| 8 | Feed and follow system | 4, 5 |
| 9 | Admin/curadoria API | 4, 3 |
| 10 | Worker: Camara sync | 3 |
| 11 | Worker: Senado sync | 3 |
| 12 | Worker: Gastos + Votacoes sync | 10, 11 |
| 13 | Frontend: Landing page | 7 |
| 14 | Frontend: Auth pages | 4 |
| 15 | Frontend: Dashboard | 7, 14 |
| 16 | Frontend: Perfil do politico | 6, 14 |
| 17 | Frontend: Feed | 8, 14 |
| 18 | Frontend: Navigation/Layout | 14 |
| 19 | Integration testing | All above |
| 20 | Production deploy prep | All above |
