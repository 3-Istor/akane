import pytest
from sqlalchemy import func, select

from app import security
from app.main import app
from app.models import User
from app.security import current_user
from app.services.users import get_or_create_user


@pytest.fixture(autouse=True)
def probe_route():
    @app.get("/api/_probe_me")
    def probe(user: User = security.Depends(current_user)):
        return {"sub": user.sub, "display_name": user.display_name}

    yield
    app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", "") != "/api/_probe_me"]


def test_missing_token_is_401(client):
    assert client.get("/api/_probe_me").status_code == 401


def test_token_without_sub_is_401(client, monkeypatch):
    monkeypatch.setattr(security, "_decode", lambda token: {})
    r = client.get("/api/_probe_me", headers={"Authorization": "Bearer x"})
    assert r.status_code == 401


def test_first_call_creates_user(client, db, as_user):
    claims = as_user()
    assert client.get("/api/_probe_me").json() == {"sub": "u1", "display_name": "Brian"}
    get_or_create_user(db, claims["sub"], "Brian")
    get_or_create_user(db, claims["sub"], "Brian")
    assert db.scalar(select(func.count()).select_from(User)) == 1


# Real RS256 signatures against a locally generated key: only the JWKS lookup is faked.
@pytest.fixture
def signer(monkeypatch):
    import time

    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa

    from app.config import get_settings

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class FakeJwks:
        def get_signing_key_from_jwt(self, token):
            return type("K", (), {"key": key.public_key()})()

    monkeypatch.setattr(security, "_jwks", lambda: FakeJwks())
    now = int(time.time())
    base = {"iss": get_settings().oidc_issuer, "sub": "u9", "iat": now, "exp": now + 300}

    def sign(**changes):
        claims = {**base, **changes}
        claims = {k: v for k, v in claims.items() if v is not None}
        return jwt.encode(claims, key, algorithm="RS256")

    return sign


def _probe(client, token):
    return client.get("/api/_probe_me", headers={"Authorization": f"Bearer {token}"})


def test_valid_signed_token_is_accepted(client, signer):
    assert _probe(client, signer()).json()["sub"] == "u9"


def test_token_without_exp_is_401(client, signer):
    assert _probe(client, signer(exp=None)).status_code == 401


def test_expired_token_is_401(client, signer):
    import time

    assert _probe(client, signer(exp=int(time.time()) - 3600)).status_code == 401


def test_token_without_iss_is_401(client, signer):
    assert _probe(client, signer(iss=None)).status_code == 401
