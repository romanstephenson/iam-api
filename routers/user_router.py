from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, status, Body
from entity.user_model import get_user_by_username
from utils.logging_config import setup_logger
from auth.dependencies import get_current_username
from fastapi.security import OAuth2PasswordBearer
from bson import ObjectId, errors
from core.database import db, assert_db_alive
from core.config import settings
from datetime import datetime, timezone
from entity.audit_model import AuditLog, write_audit_log


logger = setup_logger(__name__)

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(settings.TOKEN_URL)

@router.get("/profile")
async def profile(username: str = Depends(get_current_username)):
    await assert_db_alive()

    try:
        logger.info(f"User: {username} requested profile details")
        user = await get_user_by_username(username)

        if not user:
            logger.warning("User not found for token subject: %s", username)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        

        # Resolve role name
        role_name = None
        if user.get("role_id"):
            role_doc = await db.roles.find_one({"_id": user["role_id"]})
            if role_doc:
                role_name = role_doc["name"]
                logger.info(f"User role found with name: {role_name}")

        # Resolve company name
        company_name = None
        if user.get("company_id"):
            company_doc = await db.companies.find_one({"_id": user["company_id"]})
            if company_doc:
                company_name = company_doc["name"]
                logger.info(f"User associated company found with name: {company_name}")

        logger.info(f"User details found and will be returned")


        return {
            "username": user["username"],
            "firstname" : user["firstname"],
            "lastname" : user["lastname"],
            "gender" : user["gender"],
            "email": user["email"],
            "role": role_name, #user.get("role"),
            "company": company_name, # str(user.get("company_id")) if user.get("company_id") else None,
            "_id": str(user.get("_id")) if user.get("_id") else None
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Unexpected error in profile endpoint: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.put("/update-role-company")
async def update_user_role_and_company(
    company_id: str = Body(default=None),
    role: str = Body(default=None),
    username: str = Depends(get_current_username)
):
    await assert_db_alive()

    try:

        update_fields = {}

        if company_id:
            try:
                company_obj_id = ObjectId(company_id)
                company_doc = await db.companies.find_one({"_id": company_obj_id})
                if not company_doc:
                    raise HTTPException(status_code=400, detail="Company does not exist")
                update_fields["company_id"] = company_obj_id
            except errors.InvalidId:
                raise HTTPException(status_code=400, detail="Invalid company ID format")
            
        if role:
            try:
                role_obj_id = ObjectId(role)
                role_doc = await db.roles.find_one({"_id": role_obj_id})
                if not role_doc:
                    raise HTTPException(status_code=400, detail="Role does not exist")
                update_fields["role_id"] = role_obj_id
            except errors.InvalidId:
                raise HTTPException(status_code=400, detail="Invalid role ID format")

        if not update_fields:
            raise HTTPException(status_code=400, detail="No update fields provided")

        update_fields["updated_at"] = datetime.now(timezone.utc)

        result = await db.users.update_one({"username": username}, {"$set": update_fields})
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="User not found or no changes applied")

        await write_audit_log(AuditLog(
            user_id=username,
            action="user_updated_profile",
            target_id=username
        ))

        logger.info("User %s updated: %s", username, update_fields)
        return {"message": "User updated successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update user %s: %s", username, str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.put("/admin/update-user")
async def admin_update_user(
    target_username: str = Body(...),
    company_id: str = Body(default=None),
    role: str = Body(default=None),
    admin_username: str = Depends(get_current_username)
):
    await assert_db_alive()
    try:
        update_fields = {}
        target_username = target_username.strip().lower()

        if company_id:
            try:
                company_obj_id = ObjectId(company_id)
                company_doc = await db.companies.find_one({"_id": company_obj_id})
                if not company_doc:
                    raise HTTPException(status_code=400, detail="Company does not exist")
                update_fields["company_id"] = company_obj_id
            except errors.InvalidId:
                raise HTTPException(status_code=400, detail="Invalid company ID format")

        if role:
            try:
                role_obj_id = ObjectId(role)
                role_doc = await db.roles.find_one({"_id": role_obj_id})
                if not role_doc:
                    raise HTTPException(status_code=400, detail="Role does not exist")
                update_fields["role_id"] = role_obj_id
            except errors.InvalidId:
                raise HTTPException(status_code=400, detail="Invalid role ID format")

        if not update_fields:
            raise HTTPException(status_code=400, detail="No update fields provided")

        update_fields["updated_at"] = datetime.now(timezone.utc)

        result = await db.users.update_one({"username": target_username}, {"$set": update_fields})
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Target user not found or no changes applied")

        await write_audit_log(AuditLog(
            user_id=admin_username,
            action="admin_updated_user",
            target_id=target_username
        ))

        logger.info("Admin %s updated user %s: %s", admin_username, target_username, update_fields)
        return {"message": "User updated successfully by admin"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Admin %s failed to update user %s: %s", admin_username, target_username, str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.get("/users")
async def list_users(role: Optional[str] = None, company_id: Optional[str] = None, admin_username: str = Depends(get_current_username)):
    await assert_db_alive()

    try:
        query = {}

        if role:
            try:
                query["role_id"] = ObjectId(role)
            except errors.InvalidId:
                logger.error("Invalid role ID format")
                raise HTTPException(status_code=400, detail="Invalid role ID format")

        if company_id:
            try:
                query["company_id"] = ObjectId(company_id)
            except errors.InvalidId:
                logger.error("Invalid company ID format")
                raise HTTPException(status_code=400, detail="Invalid company ID format")

        users = await db.users.find(query).to_list(100)

        response = []
        for u in users:
            # Resolve role name
            role_name = None
            if u.get("role_id"):
                role_doc = await db.roles.find_one({"_id": u["role_id"]})
                if role_doc:
                    role_name = role_doc["name"]

            # Resolve company name
            company_name = None
            if u.get("company_id"):
                company_doc = await db.companies.find_one({"_id": u["company_id"]})
                if company_doc:
                    company_name = company_doc["name"]


            response.append( {
            "username": u["username"],
            "firstname" : u["firstname"],
            "lastname" : u["lastname"],
            "gender" : u["gender"],
            "email": u["email"],
            "role": role_name, #user.get("role"),
            "company": company_name, # str(user.get("company_id")) if user.get("company_id") else None,
            "_id": str(u.get("_id")) if u.get("_id") else None
        })

        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Unexpected error in users endpoint: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")
    

    
@router.put("/admin/deactivate-user")
async def deactivate_user(target_username: str = Body(...), admin_username: str = Depends(get_current_username)):
    
    await assert_db_alive()
    
    try:
        
        target_username = target_username.strip().lower()
        logger.info(f"Beginning user deactivation: {target_username}")
        
        result = await db.users.update_one(
            {"username": target_username},
            {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}}
        )
        
        if result.modified_count == 0:
            logger.error("User not found or already inactive")
            raise HTTPException(status_code=404, detail="User not found or already inactive")

        await write_audit_log(AuditLog(
            user_id=admin_username,
            action="user_deactivated",
            target_id=target_username
        ))

        logger.info("User deactivated successfully")
        return {"message": "User deactivated successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update user %s: %s", target_username, str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")