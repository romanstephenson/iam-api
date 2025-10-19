from pydantic import BaseModel,Field
from typing import Optional, List
from datetime import datetime, timezone
from bson import ObjectId
from core.database import db
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

# Pydantic schema
class CaseCreate(BaseModel):
    patient_id: str
    user_id: str
    company_id: str
    status: Optional[str] = "open"
    tags: Optional[List[str]] = []
    notes: Optional[str] = None

class CaseInDB(BaseModel):
    patient_id: str
    user_id: ObjectId
    company_id: ObjectId
    status: str
    created_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
    tags: List[str] = []
    notes: Optional[str] = None

    model_config = {"arbitrary_types_allowed": True}

# MongoDB operations
async def create_case(case: CaseCreate):
    try:
        case_doc = {
            "patient_id": case.patient_id,
            "user_id": ObjectId(case.user_id),
            "company_id": ObjectId(case.company_id),
            "status": case.status,
            "created_at": datetime.now(timezone.utc),
            "tags": case.tags,
            "notes": case.notes
        }
        result = await db.cases.insert_one(case_doc)
        logger.info("Case created with ID: %s", result.inserted_id)
        return case_doc
    except Exception as e:
        logger.error("Error creating case: %s", str(e))
        raise

async def get_case_by_id(case_id: str):
    try:
        return await db.cases.find_one({"_id": ObjectId(case_id)})
    except Exception as e:
        logger.error("Error retrieving case by ID %s: %s", case_id, str(e))
        return None