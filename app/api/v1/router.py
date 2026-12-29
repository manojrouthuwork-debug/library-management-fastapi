from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import books, borrow, categories, health, members

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(categories.router)
api_router.include_router(books.router)
api_router.include_router(members.router)
api_router.include_router(borrow.router)
