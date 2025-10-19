from pydantic import BaseModel, Field
from typing import Optional, Dict
from datetime import datetime, timezone
from bson import ObjectId
from core.database import db
from utils.logging_config import setup_logger

logger = setup_logger(__name__)

class TokenEntry(BaseModel):
    user_id: str
    token: str
    user_agent: Optional[dict] = {}
    ip_address: Optional[str] = None
    expires_at: datetime
    created_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
    revoked: Optional[bool] = False

    model_config = {"arbitrary_types_allowed": True}

async def write_token(token_data: TokenEntry):
    try:
        token_doc = {
            "user_id": ObjectId(token_data.user_id),
            "token": token_data.token,
            "user_agent": token_data.user_agent,
            "ip_address": token_data.ip_address,
            "expires_at": token_data.expires_at,
            "created_at": token_data.created_at,
            "revoked": token_data.revoked
        }
        result = await db.tokens.insert_one(token_doc)
        logger.info("Token logged with ID: %s", result.inserted_id)
        return token_doc
    except Exception as e:
        logger.error("Failed to log token: %s", str(e))
        raise

async def get_token(token: str):
    try:
        return await db.tokens.find_one({"token": token})
    except Exception as e:
        logger.error("Failed to retrieve token: %s", str(e))
        return None