from fastapi import APIRouter, HTTPException, status, Depends
from entity.token_model import TokenEntry, write_token, get_token
from auth.dependencies import get_current_user
from fastapi.security import OAuth2PasswordBearer
from utils.logging_config import setup_logger
from core.database import db, assert_db_alive
from bson import ObjectId
from core.config import settings

logger = setup_logger(__name__)

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(settings.TOKEN_URL)

@router.post("/tokens", status_code=status.HTTP_201_CREATED)
async def create(entry: TokenEntry, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        logger.info(f"Creating token for user: {user}")
        result = await write_token(entry)
        result["_id"] = str(result["_id"])
        logger.info("Token created successfully.")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to store token: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.get("/tokens/{token}")
async def read(token: str, user: str = Depends(get_current_user)):
    await assert_db_alive()
    try:
        result = await get_token(token)
        if not result:
            logger.error(f"Token not found for user: {user}")
            raise HTTPException(status_code=404, detail="Token not found")
        
        result["_id"] = str(result["_id"])

        return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to retrieve token: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")
    

