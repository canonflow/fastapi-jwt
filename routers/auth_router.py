from datetime import timedelta
from typing import Annotated
from fastapi import (
    APIRouter, 
    Depends, 
    HTTPException
)
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from starlette import status
from database.config import EXPIRES_TIME_IN_MINUTES
from database.dependency import db_dependency
from models.domain.user import User
from models.web.user_create_request import CreateUserRequest
from models.web.token_response import TokenResponse

from services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=['auth'])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_user(
    db: db_dependency, 
    create_user_request: CreateUserRequest,
    auth_service: Annotated[AuthService, Depends()]    
):
    """
    Creates a new user with a hashed password and stores it in the database.
    """
    try:
        # Cek
        existing_user = db.query(User).filter(User.username == create_user_request.username).first()
        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Username already exists"
            )

        user_data = await auth_service.create_user(
            create_user_request.username,
            create_user_request.password,
            db
        )

        return {
            "message": "New user created successfully",
            "code": 201,
            "data": user_data.model_dump()
        }
    except IntegrityError as e:
        db.rollback()
        
        # Handle different database errors
        if "unique constraint" in str(e.orig).lower() or "duplicate key" in str(e.orig).lower():
            raise HTTPException(
                status_code=400,
                detail="Username already exists"
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="Database constraint violation"
            )
    except HTTPException:
        db.rollback()
        raise  # Re-raise HTTPException
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/token', response_model=TokenResponse)
async def login_for_access(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    auth_service: Annotated[AuthService, Depends()]
):
    """
    Authenticates user credentials and returns a JWT token if valid.
    """
    user = auth_service.authenticate_user(form_data.username, form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Could not validate User"
        )
    username = user.username
    user_id = user.id
    token = auth_service.create_access_token(username, user_id, timedelta(minutes=EXPIRES_TIME_IN_MINUTES))

    return TokenResponse(
        access_token=token,
        token_type="bearer"
    ).model_dump()