"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from .database import Base, engine
from .routers import admin, leads, stats

Base.metadata.create_all(bind=engine)

app = FastAPI(title="MiniCRM")


@app.exception_handler(IntegrityError)
async def integrity_error_handler(_, exc: IntegrityError):
    """Handle database constraint violations with user-friendly messages."""

    msg = str(exc.orig)
    detail = msg
    upper = msg.upper()
    if "FOREIGN KEY" in upper:
        detail = "Referenced resource does not exist (foreign key failed)."
    elif "UNIQUE" in upper:
        detail = "Duplicate entry violates a uniqueness constraint."
    elif "CHECK" in upper:
        detail = "Value violates a check constraint."

    return JSONResponse(status_code=400, content={"detail": detail})


@app.exception_handler(ValueError)
async def value_error_handler(_, exc: ValueError):
    """Handle value validation errors from business logic/schemas."""

    return JSONResponse(status_code=400, content={"detail": str(exc)})


app.include_router(admin.router)
app.include_router(leads.router)
app.include_router(stats.router)
