from fastapi import APIRouter, HTTPException, Depends, status, Body
from fastapi.security import OAuth2PasswordBearer
from typing import List
from core.database import db, assert_db_alive
from core.config import settings
from utils.logging_config import setup_logger
from auth.dependencies import get_current_username
from entity.role_model import RoleCreate, get_all_roles, create_role, get_role_by_name, delete_role_by_name
from entity.audit_model import AuditLog, write_audit_log

logger = setup_logger(__name__)

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=settings.TOKEN_URL)

# --------------------
# Get all roles
# --------------------
@router.get("/roles", response_model=List[RoleCreate])
async def list_roles(username: str = Depends(get_current_username)):
    """
    Retrieve all available roles in the system.
    """
    await assert_db_alive()

    try:
        logger.info("User %s requested role list", username)
        roles = await get_all_roles()
        return roles
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to fetch roles: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


# --------------------
# Add a new role
# --------------------
@router.post("/create", status_code=201)
async def add_role(role: RoleCreate, username: str = Depends(get_current_username)):
    """
    Add a new role (admin function).
    """
    await assert_db_alive()

    try:
        logger.info("User %s attempting to add role: %s", username, role.name)

        existing = await get_role_by_name(role.name)
        if existing:
            logger.warning("Role already exists: %s", role.name)
            raise HTTPException(status_code=400, detail="Role already exists")

        role_id = await create_role(role)

        await write_audit_log(AuditLog(
            user_id=username,
            action="created_role",
            target_id=role.name
        ))

        logger.info("Role created successfully: %s", role.name)
        return {"message": "Role created", "role_id": role_id}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create role: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


# --------------------
# Delete a role by name
# --------------------
@router.delete("/remove/{role_name}")
async def remove_role(role_name: str, username: str = Depends(get_current_username)):
    """
    Delete a role by its name (admin function).
    """
    await assert_db_alive()

    try:
        logger.info("User %s attempting to delete role: %s", username, role_name)

        deleted_count = await delete_role_by_name(role_name)

        if deleted_count == 0:
            logger.warning("Attempted to delete non-existent role: %s", role_name)
            raise HTTPException(status_code=404, detail="Role not found")

        await write_audit_log(AuditLog(
            user_id=username,
            action="deleted_role",
            target_id=role_name
        ))

        logger.info("Role deleted successfully: %s", role_name)
        return {"message": "Role deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete role %s: %s", role_name, str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")
