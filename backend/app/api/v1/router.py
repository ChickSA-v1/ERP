"""API v1 router aggregating all endpoints."""

from fastapi import APIRouter

from app.api.v1 import auth, categories, dashboard, documents, expenses, review, users

api_router = APIRouter()

# Include all routers
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(expenses.router, prefix="/expenses", tags=["expenses"])
api_router.include_router(review.router, prefix="/review", tags=["review"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(categories.router, prefix="/categories", tags=["categories"])
