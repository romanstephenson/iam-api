from fastapi import APIRouter, HTTPException, Depends, status, Body
from fastapi.security import OAuth2PasswordBearer
from typing import List
from core.database import assert_db_alive
from core.config import settings
from utils.logging_config import setup_logger
from auth.dependencies import get_current_username
from entity.plan_model import PlanCreate, PlanInDB, create_plan, get_all_plans, get_plan_by_name, delete_plan_by_name
from entity.audit_model import AuditLog, write_audit_log

plan_router = APIRouter()
logger = setup_logger(__name__)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=settings.TOKEN_URL)

# ----------------------
# List all plans
# ----------------------
@plan_router.get("/plans", response_model=List[PlanInDB])
async def list_plans(username: str = Depends(get_current_username)):
    await assert_db_alive()
    try:
        logger.info("User %s requested plan list", username)
        return await get_all_plans()
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error listing plans: %s", str(e))
        raise HTTPException(status_code=500, detail="Failed to retrieve plans")

# ----------------------
# Add a new plan
# ----------------------
@plan_router.post("/create", status_code=201)
async def add_plan(plan: PlanCreate, username: str = Depends(get_current_username)):
    await assert_db_alive()
    try:
        existing = await get_plan_by_name(plan.name)
        if existing:
            logger.warning("Plan already exists: %s", plan.name)
            raise HTTPException(status_code=400, detail="Plan already exists")

        plan_id = await create_plan(plan)
        await write_audit_log(AuditLog(
            user_id=username,
            action="created_plan",
            target_id=plan.name
        ))

        logger.info("Plan %s created by %s", plan.name, username)
        return {"message": "Plan created successfully", "plan_id": plan_id}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create plan %s: %s", plan.name, str(e))
        raise HTTPException(status_code=500, detail="Failed to create plan")

# ----------------------
# Delete a plan
# ----------------------
@plan_router.delete("/{plan_name}")
async def remove_plan(plan_name: str, username: str = Depends(get_current_username)):
    await assert_db_alive()
    try:
        deleted = await delete_plan_by_name(plan_name)
        if deleted == 0:
            raise HTTPException(status_code=404, detail="Plan not found")

        await write_audit_log(AuditLog(
            user_id=username,
            action="deleted_plan",
            target_id=plan_name
        ))

        logger.info("Plan %s deleted by %s", plan_name, username)
        return {"message": "Plan deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete plan %s: %s", plan_name, str(e))
        raise HTTPException(status_code=500, detail="Failed to delete plan")
