from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
from bson import ObjectId
from core.database import db
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

# --------------------
# Pydantic Models
# --------------------

class PlanCreate(BaseModel):
    name: str
    label: str
    description: Optional[str] = None
    max_users: int
    status: bool = True


class PlanInDB(PlanCreate):
    id: str  # This is ObjectId as a string
    created_at: datetime
    updated_at: datetime

plan_collection = db.plan  # use 'plan' as collection name

# --------------------
# CRUD Operations
# --------------------

async def create_plan(plan_data: PlanCreate):
    try:
        now = datetime.now(timezone.utc)
        plan_dict = plan_data.model_dump()
        plan_dict.update({
            "created_at": now,
            "updated_at": now
        })

        result = await plan_collection.insert_one(plan_dict)
        logger.info("Created plan: %s", plan_data.name)
        return str(result.inserted_id)
    except Exception as e:
        logger.error("Error creating plan %s: %s", plan_data.name, str(e))
        raise RuntimeError("Error creating plan")


async def get_plan_by_name(name: str):
    try:
        return await plan_collection.find_one({"name": name})
    except Exception as e:
        logger.error("Error fetching plan by name %s: %s", name, str(e))
        raise RuntimeError("Error retrieving plan")


async def get_all_plans():
    try:
        cursor = plan_collection.find({})
        plans = []
        async for doc in cursor:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            plans.append(PlanInDB(**doc))
        return plans
    except Exception as e:
        logger.error("Error retrieving plans: %s", str(e))
        raise RuntimeError("Error retrieving plans")


async def delete_plan_by_name(name: str):
    try:
        result = await plan_collection.delete_one({"name": name})
        if result.deleted_count:
            logger.info("Deleted plan: %s", name)
        else:
            logger.warning("No plan found to delete: %s", name)
        return result.deleted_count
    except Exception as e:
        logger.error("Error deleting plan %s: %s", name, str(e))
        raise RuntimeError("Error deleting plan")
