from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime, timezone
from bson import ObjectId
from core.database import db
from utils.logging_config import setup_logger
from entity.audit_model import AuditLog, write_audit_log


logger = setup_logger(__name__)

# Pydantic schemas
class CompanyCreate(BaseModel):
    name: str
    companyemail : EmailStr
    plan: Optional[str] = None
    status: Optional[str] = "active"
    tags: Optional[List[str]] = []
    notes: Optional[str] = None
    created_by : str
    created_at: datetime
    updated_at : datetime

class CompanyInDB(BaseModel):
    name: str
    companyemail : EmailStr
    plan: Optional[ObjectId] = None
    status: Optional[str] = "active"
    tags: List[str] = []
    notes: Optional[str] = None
    deleted: Optional[bool] = False
    _id: Optional[ObjectId] = None
    created_by : Optional[str]
    created_at: datetime
    updated_at : datetime

    model_config = {"arbitrary_types_allowed": True}

# MongoDB-based company management
async def create_company(company: CompanyCreate):
    try:

        normalized_name = company.name.strip().lower()

        existing = await db.companies.find_one({"name": normalized_name})
        if existing:
            logger.warning("Company already exists: %s", normalized_name)
            return None

        company_doc = {
            "name": normalized_name,
            "companyemail" : company.companyemail,
            "plan": ObjectId(company.plan) if company.plan else None,
            "status": company.status,
            "tags": company.tags,
            "notes": company.notes,
            "deleted": False,
            "created_by": ObjectId(company.created_by) if company.created_by else None,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc)

        }

        result = await db.companies.insert_one(company_doc)
        logger.info("Company created with ID: %s", result.inserted_id)

        # Audit log
        audit_log = AuditLog(
            user_id=company.created_by or str(result.inserted_id),
            action="company_created",
            target_id=str(result.inserted_id)
        )
        await write_audit_log(audit_log)

        return company_doc

    except Exception as e:
        logger.error("Failed to create company: %s", str(e))
        raise

async def get_company_by_id(company_id: str):
    try:
        #return await db.companies.find_one({"_id": ObjectId(company_id)})
        return await db.companies.find_one({ "_id": ObjectId(company_id), "deleted": False })

    except Exception as e:
        logger.error("Failed to retrieve company %s: %s", company_id, str(e))
        return None

async def update_company(company_id: str, update_data: dict):
    try:
        update_data["updated_at"] = datetime.now(timezone.utc)
        result = await db.companies.update_one(
            {"_id": ObjectId(company_id)},
            {"$set": update_data}
        )
        return result.modified_count
    except Exception as e:
        logger.error("Failed to update company %s: %s", company_id, str(e))
        raise
