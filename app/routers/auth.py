from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas import AuthTokenResponse, DummyLoginRequest, LoginRequest, RegisterRequest, RegisterResponse, to_user_response
from app.services import auth as auth_service


router = APIRouter(tags=["Auth"])


@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    user = auth_service.register(db, data)
    return RegisterResponse(user=to_user_response(user))


@router.post("/login", response_model=AuthTokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    token = auth_service.login(db, data)
    return AuthTokenResponse(token=token)


@router.post("/dummyLogin", response_model=AuthTokenResponse)
def dummy_login(data: DummyLoginRequest, db: Session = Depends(get_db)):
    token = auth_service.dummy_login(db, data.role)
    return AuthTokenResponse(token=token)
