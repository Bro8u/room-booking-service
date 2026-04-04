from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas import DummyLoginRequest, DummyLoginResponse
from app.services import auth as auth_service


router = APIRouter(tags=["Auth"])


@router.post("/dummyLogin", response_model=DummyLoginResponse)
def dummy_login(data: DummyLoginRequest, db: Session = Depends(get_db)):
    token = auth_service.dummy_login(db, data.role)
    return DummyLoginResponse(token=token)
