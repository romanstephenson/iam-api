from pydantic import BaseModel
from datetime import datetime, timezone
from bson import ObjectId
from core.database import db
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

class AuditLog(BaseModel):
    user_id: str
    action: str
    target_id: str
    timestamp: datetime = datetime.now(timezone.utc)

    model_config = {"arbitrary_types_allowed": True}

async def write_audit_log(log: AuditLog):
    try:
        log_doc = {
            "user_id": ObjectId(log.user_id),
            "action": log.action,
            "target_id": ObjectId(log.target_id),
            "timestamp": log.timestamp
        }
        result = await db.audit_logs.insert_one(log_doc)
        logger.info("Audit log created with ID: %s", result.inserted_id)
        return log_doc
    except Exception as e:
        logger.error("Failed to create audit log: %s", str(e))
        raise

async def get_audit_logs_by_user(user_id: str):
    try:
        return await db.audit_logs.find({"user_id": ObjectId(user_id)}).to_list(length=100)
    except Exception as e:
        logger.error("Failed to fetch audit logs for user %s: %s", user_id, str(e))
        return []
