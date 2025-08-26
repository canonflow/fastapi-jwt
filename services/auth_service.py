from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import Depends, HTTPException
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer
from starlette import status
from models.domain.user import User
from database.dependency import db_dependency
from models.web.user_response import UserResponse
from database.config import (
    SECRET_KEY,
    ALGORITHM
)
from jose import JWTError, jwt

BCRYPT_CONTEXT = CryptContext(schemes=["bcrypt"], deprecated="auto")
OAUTH2_BEARER = OAuth2PasswordBearer(tokenUrl="/auth/token")

class AuthService:
    def __init__(self, db: db_dependency) -> None:
        self.db = db

    async def create_user(self, username: str, password: str) -> UserResponse:
        user = User(
            username=username,
            hashed_password=BCRYPT_CONTEXT.hash(password)
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        return UserResponse.model_validate(user)


    def authenticate_user(self, username: str, password: str) -> User | bool:
        """
        Verifies the username and password against stored hashed password.
        Returns the user if authentication is successful, otherwise returns False.
        """
        user = self.db.query(User).filter(User.username == username).first()
        if not user:
            return False
        if not BCRYPT_CONTEXT.verify(password, user.hashed_password):
            return False
        return user

    def create_access_token(self, username: str, user_id: int, expires_delta: timedelta):
        """
        Generates a JWT access token with an expiration time.
        """
        encode = {
            "sub": username,
            "id": user_id
        }
        expires = datetime.now(tz=timezone.utc) + expires_delta
        encode.update({
            "exp": expires
        })

        return jwt.encode(
            encode,
            SECRET_KEY,
            algorithm=ALGORITHM
        )

    @staticmethod
    def get_current_user(token: Annotated[str, Depends(OAUTH2_BEARER)]):
        """
        Decodes the JWT token and retrieves user details.
        Raises an exception if the token is invalid or expired.
        """
        try:
            payload = jwt.decode(
                token, 
                SECRET_KEY, 
                algorithms=[ALGORITHM],
                options={"verify_exp": False} 
            )
            username: str = payload.get("sub")
            user_id: str = payload.get("id")
            exp: int = payload.get("exp")

            if username is None or user_id is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Could not validate user",
                )

            # ✅ cek manual exp
            if exp is not None:
                exp_datetime = datetime.fromtimestamp(int(exp), tz=timezone.utc)
                if datetime.now(timezone.utc) > exp_datetime:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Token has expired",
                    )

            return {
                "username": username, 
                "id": user_id
            }
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate user"
            )