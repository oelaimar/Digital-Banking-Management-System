from datetime import UTC, datetime, timedelta
from enum import StrEnum

import jwt

from app.auth.exceptions import ExpiredTokenError, InvalidTokenError, WrongTokenTypeError
from app.core.config import Settings

class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"
    
class TokenService:
    def __init__(self, settings: Settings):
        self._secret = settings.jwt_secret_key
        self._algorithm = settings.jwt_algorithm
        self._access_lifetime = timedelta(minutes=settings.access_token_expire_minutes)
        self._refresh_lifetime = timedelta(days=settings.refresh_token_expire_days)
    
    @property
    def access_expires_in(self) -> int:
        return int(self._access_lifetime.total_seconds())
    
    def create_access_token(self, user_id: int, role: str) -> str:
        return self._encode(user_id, TokenType.ACCESS, self._access_lifetime, {"role" : role})
    
    def create_refresh_token(self, user_id: int) -> str:
        return self._encode(user_id, TokenType.REFRESH, self._refresh_lifetime)
    
    def _decode(self, token: str, expected_type: TokenType) -> dict:
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithm=self._algorithm,
                options={"require" : ["exp", "sub", "type"]}
            )
        except jwt.ExpiredSignatureError:
            return ExpiredTokenError()
        except jwt.InvalidTokenError:
            return InvalidTokenError()
        
        if payload.get("type") != expected_type.value:
            raise WrongTokenTypeError()
        return payload
    
    def _encode(self, user_id: int, token_type: TokenType, lifetime: timedelta, extra: dict | None = None) -> str:
        now = datetime.now(UTC)
        payload = {
            "sub" : str(user_id),
            "type" : token_type.value,
            "iat" : now,
            "exp" : now + lifetime,
            **(extra or {}),
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)
        
        