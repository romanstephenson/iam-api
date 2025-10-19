from fastapi import APIRouter, HTTPException, status, Depends
from entity.audit_model import AuditLog, write_audit_log
from auth.dependencies import get_current_user
from auth.dependencies import get_current_user
from fastapi.security import OAuth2PasswordBearer
from core.database import db, assert_db_alive
from utils.logging_config import setup_logger
from core.database import assert_db_alive
from core.config import settings

logger = setup_logger(__name__)

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(settings.TOKEN_URL)

@router.post("/audit", status_code=status.HTTP_201_CREATED)
async def submit_audit_log(entry: AuditLog, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        logger.info(f"Writing audit log for user: {user}")
        result = await write_audit_log(entry)
        result["_id"] = str(result.get("_id", ""))

        logger.info("Log entry created successfully")
        
        return result
    except Exception as e:
        logger.error("Failed to log audit action: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")
