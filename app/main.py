from fastapi import FastAPI

from app.db import create_db_and_tables
from app.errors import register_exception_handlers
from app.routers import auth, bookings, info, rooms, schedules, slots


app = FastAPI(
    title="Room Booking Service",
    version="1.0.0",
    description="Service for booking meeting rooms",
)


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()


register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(rooms.router)
app.include_router(schedules.router)
app.include_router(slots.router)
app.include_router(bookings.router)
app.include_router(info.router)
