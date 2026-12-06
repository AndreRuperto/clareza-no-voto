from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# O bcrypt usa só os primeiros 72 bytes da senha (e a versão 5 recusa mais que isso).
SENHA_MAX_BYTES = 72


def _cabe_no_bcrypt(senha: str) -> str:
    if len(senha.encode("utf-8")) > SENHA_MAX_BYTES:
        raise ValueError(f"A senha pode ter no máximo {SENHA_MAX_BYTES} bytes")
    return senha


class RegisterRequest(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=8, max_length=SENHA_MAX_BYTES)
    nome: str = Field(min_length=1, max_length=200)

    _senha_bytes = field_validator("senha")(_cabe_no_bcrypt)


class LoginRequest(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1, max_length=SENHA_MAX_BYTES)

    _senha_bytes = field_validator("senha")(_cabe_no_bcrypt)


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    email: str
    nome: str | None

    model_config = ConfigDict(from_attributes=True)
