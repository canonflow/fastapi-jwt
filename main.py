from typing import Annotated
from starlette import status
import uvicorn
from fastapi import Depends, FastAPI
from database.config import engine
from database.dependency import db_dependency
from routers.auth_router import router as auth_router
import models.domain.user
from fastapi.middleware.cors import CORSMiddleware

from services.auth_service import AuthService

app = FastAPI()
app.include_router(auth_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,  # PENTING untuk cookies
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

models.domain.user.Base.metadata.create_all(bind=engine)

user_dependency = Annotated[dict, Depends(AuthService.get_current_user)]

@app.get('/', status_code=status.HTTP_200_OK)
async def user(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    return {
        "user": user
    }
