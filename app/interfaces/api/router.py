# app/interfaces/api/router.py

from fastapi import APIRouter

from app.interfaces.api.routes import proxy, tasks

router = APIRouter()

# REGISTER ROUTES
router.include_router(proxy.router, prefix="/proxy", tags=["proxy"])
router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])