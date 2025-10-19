from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, timezone
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from auth.auth_handler import get_password_hash
from core.database import db
from utils.logging_config import setup_logger
from fastapi import HTTPException
from entity.audit_model import AuditLog, write_audit_log

logger = setup_logger(__name__)


# Pydantic schemas
class UserCreate(BaseModel):
    usertitle : str = "default"
    username: str
    firstname : str
    lastname : str
    gender : str
    email: EmailStr
    password: str
    role_id: Optional[str] = "user"  # new default
    company_id: Optional[str] = None
    is_active: Optional[bool] = True

class UserInDB(BaseModel):
    usertitle : str = "default"
    username: str
    firstname : str
    lastname : str
    gender : str
    email: EmailStr
    hashed_password: str
    role_id: Optional[str] = "user"
    company_id: Optional[ObjectId] = None
    email_verified: Optional[bool] = False
    last_login: Optional[datetime] = None
    is_active: Optional[bool] = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"arbitrary_types_allowed": True}

# MongoDB-based user management
async def create_user(user: UserCreate):
    try:
        normalized_email = user.email.strip().lower()
        normalized_username = user.username.strip().lower()
    
        existing_user = await db.users.find_one({"username": normalized_email})
        if existing_user:
            logger.warning("User already exists: %s", normalized_email)
            return None

        if user.role_id == "business_user" and not user.company_id:
            logger.warning("Business user must be associated with a company.")
            return "MISSING_COMPANY"

        user_dict = {
            "usertitle" : user.usertitle,
            "username": normalized_username,
            "firstname" : user.firstname,
            "lastname" : user.lastname,
            "gender" : user.gender,
            "email": normalized_email,
            "hashed_password": get_password_hash(user.password),
            "role_id": user.role_id,
            "company_id": ObjectId(user.company_id) if user.company_id else None,
            "email_verified": False,
            "last_login": None,
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)
        }

        result = await db.users.insert_one(user_dict)
        logger.info("User created successfully with username: %s and record ID: %s", normalized_username, result.inserted_id)

       # log audit
        audit_log = AuditLog(
            user_id=str(result.inserted_id),
            action="user_account_created",
            target_id=str(result.inserted_id)
        )
        await write_audit_log(audit_log)

        return user_dict
    
    except DuplicateKeyError as e:
        key = e.details.get('keyValue', {}).get('email')

        if key:
            logger.warning("Email already exists: %s", key)
            raise HTTPException(status_code=400, detail=f"Email '{key}' is already in use.")
        else:
            raise HTTPException(status_code=400, detail="Duplicate key error.")

    except Exception as e:
        logger.error("Unexpected error in create_user: %s", str(e))
        raise

async def get_user_by_username(username: str):
    return await db.users.find_one({"username": username.strip().lower()})

async def get_user_by_email(email: str):
    return await db.users.find_one({"email": email.strip().lower()})
