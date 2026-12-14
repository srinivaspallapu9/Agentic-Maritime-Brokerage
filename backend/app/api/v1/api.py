from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.customer import router as customer_router
from app.api.v1.admin import router as admin_router
from app.api.v1.route_agent import router as route_agent_router
from app.api.v1.quotations import router as quotations_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(customer_router)
api_router.include_router(admin_router)
api_router.include_router(route_agent_router)
api_router.include_router(quotations_router)
