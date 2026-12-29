from fastapi import APIRouter, Depends

from app.api.v1.auth import router as auth_router
from app.api.v1.health import router as health_router
from app.api.v1.members import router as members_router
from app.api.v1.member_photos import router as member_photos_router
from app.api.v1.google_drive import router as google_drive_router
from app.api.v1.plans import router as plans_router
from app.api.v1.memberships import router as memberships_router
from app.api.v1.payments import router as payments_router
from app.api.v1.settings import router as settings_router
from app.api.v1.reminders import router as reminders_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.reports import router as reports_router
from app.api.v1.activity import router as activity_router
from app.api.v1.overview import router as overview_router
from app.security.dependencies import get_current_owner

api_router = APIRouter()

# Health and Firebase owner bootstrap are public. Google Drive's connect and
# status endpoints enforce the owner dependency individually; its OAuth
# callback is intentionally public and protected by a one-time stored state.
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(google_drive_router)
api_router.include_router(overview_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(members_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(member_photos_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(plans_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(memberships_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(payments_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(settings_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(reminders_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(notifications_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(reports_router, dependencies=[Depends(get_current_owner)])
api_router.include_router(activity_router, dependencies=[Depends(get_current_owner)])
