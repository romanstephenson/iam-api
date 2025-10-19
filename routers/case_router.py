from fastapi import APIRouter, HTTPException, status, Depends
from entity.case_model import CaseCreate, create_case, get_case_by_id
from utils.logging_config import setup_logger
from auth.dependencies import get_current_user
from fastapi.security import OAuth2PasswordBearer
from core.database import db, assert_db_alive
from bson import ObjectId, errors
from core.config import settings
from datetime import datetime, timezone

logger = setup_logger(__name__)

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(settings.TOKEN_URL)

@router.post("/case", status_code=status.HTTP_201_CREATED)
async def create(case: CaseCreate, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        case_doc = case.model_dump()

        # Validate company_id
        try:
            company_obj_id = ObjectId(case_doc["company_id"])
        except (errors.InvalidId, KeyError):
            raise HTTPException(status_code=400, detail="Invalid or missing company_id")

        company = await db.companies.find_one({"_id": company_obj_id})
        if not company:
            raise HTTPException(status_code=404, detail="Company not found")

        # Inject metadata
        case_doc["company_id"] = company_obj_id
        case_doc["created_by"] = ObjectId(user)
        case_doc["created_at"] = datetime.now(timezone.utc)

        result = await create_case(case_doc)
        result["_id"] = str(result["_id"])
        result["company_id"] = str(result["company_id"])
        result["created_by"] = str(result["created_by"])

        return result
    
    except Exception as e:
        logger.error("Failed to create case: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.get("/case/{case_id}")
async def read(case_id: str, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        case = await get_case_by_id(case_id)
        if not case:
            raise HTTPException(status_code=404, detail="Case not found")

        case["_id"] = str(case["_id"])
        case["company_id"] = str(case["company_id"])
        case["created_by"] = str(case["created_by"])

        # Optionally enrich with company name and user email
        company = await db.companies.find_one({"_id": ObjectId(case["company_id"])})
        if company:
            case["company_name"] = company.get("name")

        user_doc = await db.users.find_one({"_id": ObjectId(case["created_by"])})
        if user_doc:
            case["created_by_username"] = user_doc.get("username")
            case["created_by_email"] = user_doc.get("email")

        return case
        
    except Exception as e:
        logger.error("Failed to fetch case: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")