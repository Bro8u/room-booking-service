from fastapi import APIRouter

from app.schemas import InfoResponse


router = APIRouter(tags=["Info"])


@router.get("/_info", response_model=InfoResponse)
def info():
    return InfoResponse(status="ok")
