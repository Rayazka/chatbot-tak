import base64
import hashlib
import hmac
import json
import os
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.schemas import LoginRequest, LoginResponse

_BEARER_SCHEME = HTTPBearer(auto_error=False)
_TOKEN_TTL_SECONDS = 3600


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def create_access_token(
    role: Literal["mahasiswa", "admin"],
    secret: str,
    ttl_seconds: int = _TOKEN_TTL_SECONDS,
) -> str:
    payload = {"role": role, "exp": int(time.time()) + ttl_seconds}
    body = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = _b64_encode(hmac.new(secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest())
    return f"{body}.{sig}"


def verify_access_token(token: str, secret: str) -> dict:
    try:
        body, sig = token.split(".", 1)
    except ValueError as exc:
        raise ValueError("Format token tidak valid") from exc
    expected_sig = _b64_encode(
        hmac.new(secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig, expected_sig):
        raise ValueError("Tanda tangan token tidak valid")
    payload = json.loads(_b64_decode(body).decode("utf-8"))
    if payload.get("exp", 0) < int(time.time()):
        raise ValueError("Token sudah kedaluwarsa")
    return payload


def get_current_role(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_BEARER_SCHEME),
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token autentikasi diperlukan.",
        )
    try:
        payload = verify_access_token(credentials.credentials, request.app.state.auth_secret)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    role = payload.get("role")
    if role not in {"mahasiswa", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Peran tidak dikenal.",
        )
    return role


def require_admin(role: str = Depends(get_current_role)) -> str:
    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses ditolak: hanya peran admin yang diizinkan.",
        )
    return role


def create_auth_router() -> APIRouter:
    router = APIRouter(prefix="/api/auth", tags=["auth"])

    @router.post(
        "/login",
        response_model=LoginResponse,
        summary="Masuk sebagai mahasiswa atau admin untuk memperoleh bearer token",
    )
    def login(payload: LoginRequest, request: Request):
        if payload.role == "admin":
            expected_hash = (
                request.app.state.admin_password_hash
                or os.environ.get("ADMIN_PASSWORD_HASH")
            )
            if not expected_hash or not payload.password:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Kredensial admin tidak valid.",
                )
            candidate_hash = hashlib.sha256(payload.password.encode("utf-8")).hexdigest()
            if not hmac.compare_digest(candidate_hash, expected_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Kredensial admin tidak valid.",
                )

        token = create_access_token(payload.role, request.app.state.auth_secret)
        return LoginResponse(access_token=token, token_type="bearer", role=payload.role)

    return router
