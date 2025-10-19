from entity.audit_model import AuditLog, write_audit_log
from fastapi import APIRouter, HTTPException, status, Depends
from entity.company_model import CompanyCreate, create_company, get_company_by_id, update_company
from utils.logging_config import setup_logger
from utils.data_utils import serialize_company
from fastapi.encoders import jsonable_encoder
from bson import ObjectId
from datetime import datetime, timezone
from core.database import db, assert_db_alive
from fastapi.security import OAuth2PasswordBearer
from auth.dependencies import get_current_user
from core.config import settings

logger = setup_logger(__name__)

oauth2_scheme = OAuth2PasswordBearer(settings.TOKEN_URL)

router = APIRouter()

@router.post("/company", status_code=status.HTTP_201_CREATED)
async def create(company: CompanyCreate, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        # Validate plan string and convert to ObjectId
        plan_doc = await db.plan.find_one({"name": company.plan})
        if not plan_doc:
            raise HTTPException(status_code=400, detail=f"Plan '{company.plan}' does not exist")

        company.plan = plan_doc["_id"]

        result = await create_company(company)
        if not result:
            raise HTTPException(status_code=400, detail="Company already exists or failed to create.")

        # Decode ObjectId plan to readable name
        if isinstance(result.get("plan"), ObjectId):
            plan_details = await db.plan.find_one({"_id": result["plan"]})
            if plan_details:
                result["plan"] = plan_details["name"]

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to create company: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/companies/{company_id}")
async def read(company_id: str, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        company = await get_company_by_id(company_id)
        if not company:
            raise HTTPException(status_code=404, detail="Company not found")

        if isinstance(company.get("plan"), ObjectId):
            plan_details = await db.plan.find_one({"_id": company["plan"]})
            if plan_details:
                company["plan"] = plan_details["name"]

        return company

    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to fetch company: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/companies")
async def list_all(user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        companies = await db.companies.find({"deleted": False}).to_list(100)

        for c in companies:
            # Convert plan ObjectId to full plan details
            if isinstance(c.get("plan"), ObjectId):
                plan_details = await db.plan.find_one({"_id": c["plan"]})
                if plan_details:
                    c["plan"] = {
                        "name": plan_details.get("name"),
                        "label": plan_details.get("label"),
                        "max_users": plan_details.get("max_users"),
                        "status": plan_details.get("status")
                    }

        # Clean for JSON serialization
        return [serialize_company(c) for c in companies]

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to list companies: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.put("/companies/{company_id}")
async def update(company_id: str, update_data: CompanyCreate, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        encoded_data = jsonable_encoder(update_data)
        encoded_data["updated_at"] = datetime.now(timezone.utc)

        result = await update_company(company_id, encoded_data)

        if result == 0:
            raise HTTPException(status_code=404, detail="Company not updated or not found")
        
        await write_audit_log(AuditLog(
            user_id=user,
            action="company_updated",
            target_id=company_id
        ))

        logger.info("Company updated: %s", company_id)


        return {"message": "Company updated successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update company: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.delete("/companies/{company_id}")
async def delete(company_id: str, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        result = await db.companies.update_one(
            {"_id": ObjectId(company_id)},
            {"$set": {"deleted": True, "updated_at": datetime.utcnow()}}
        )

        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Company not found or already deleted")

        await write_audit_log(AuditLog(
            user_id=user,
            action="company_deleted",
            target_id=company_id
        ))

        logger.info("Company soft-deleted: %s", company_id)
        return {"message": "Company deleted successfully"}
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to delete company: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")
