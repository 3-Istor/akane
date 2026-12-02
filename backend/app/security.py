from functools import lru_cache

import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User
from app.services.users import get_or_create_user


@lru_cache
def _jwks() -> jwt.PyJWKClient:
    issuer = get_settings().oidc_issuer
    # Cloudflare in front of Keycloak answers 403 to urllib's default User-Agent.
    return jwt.PyJWKClient(
        f"{issuer}/protocol/openid-connect/certs",
        headers={"User-Agent": "akane-backend"},
    )


def _decode(token: str) -> dict:
    key = _jwks().get_signing_key_from_jwt(token).key
    # Keycloak access tokens carry aud "account"; azp is the app's client.
    return jwt.decode(
        token,
        key,
        algorithms=["RS256"],
        issuer=get_settings().oidc_issuer,
        options={"verify_aud": False, "require": ["exp", "iss", "sub"]},
    )


def current_claims(authorization: str = Header("")) -> dict:
    token = authorization.removeprefix("Bearer ")
    if not token:
        raise HTTPException(status_code=401, detail="Not signed in")
    try:
        claims = _decode(token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    if not claims.get("sub"):
        raise HTTPException(status_code=401, detail="Invalid token")
    return claims


def current_user(claims: dict = Depends(current_claims), db: Session = Depends(get_db)) -> User:
    name = claims.get("given_name") or claims.get("preferred_username") or "Kon"
    return get_or_create_user(db, claims["sub"], name)
