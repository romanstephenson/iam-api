from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
from bson import ObjectId
from core.database import db
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

class RoleCreate(BaseModel):
    name: str
    label: str
    status: int
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class RoleInDB(RoleCreate):
    id: ObjectId
    name: str
    label: str
    status: int
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"arbitrary_types_allowed": True}

# MongoDB collection
role_collection = db.roles

# Role operations
async def create_role(role_data: RoleCreate):
    """
    Create a new role document in the database.
    """
    try:
        now = datetime.now(timezone.utc)
        role_dict = role_data.model_dump()
        role_dict.update({
            "created_at": now,
            "updated_at": now
        })

        result = await role_collection.insert_one(role_dict)
        logger.info("Created role: %s", role_data.name)
        return str(result.inserted_id)

    except Exception as e:
        logger.error("Failed to create role %s: %s", role_data.name, str(e))
        raise RuntimeError("Error occurred while creating role")

async def get_role_by_name(name: str):
    """
    Get a role document by its name.
    """
    try:
        return await role_collection.find_one({"name": name})
    except Exception as e:
        logger.error("Failed to get role by name '%s': %s", name, str(e))
        raise RuntimeError("Error occurred while retrieving role by name")


async def get_all_roles():
    """
    Get all role documents from the collection.
    """
    try:
        cursor = role_collection.find({})
        return [doc async for doc in cursor]
    except Exception as e:
        logger.error("Failed to retrieve roles: %s", str(e))
        raise RuntimeError("Error occurred while retrieving roles")


async def delete_role_by_name(name: str):
    """
    Delete a role document by its name.
    """
    try:
        result = await role_collection.delete_one({"name": name})
        if result.deleted_count:
            logger.info("Deleted role: %s", name)
        else:
            logger.warning("No role deleted (not found): %s", name)
        return result.deleted_count

    except Exception as e:
        logger.error("Failed to delete role %s: %s", name, str(e))
        raise RuntimeError("Error occurred while deleting role")
