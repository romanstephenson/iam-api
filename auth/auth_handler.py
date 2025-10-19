import os
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from passlib.context import CryptContext
from utils.logging_config import setup_logger
from core.config import settings

logger = setup_logger(__name__)

# JWT & hashing configuration
SECRET_KEY = settings.JWT_SECRET_KEY
ALGORITHM = settings.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Password hashing
def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        logger.error("Password verification failed: %s", str(e))
        return False

def get_password_hash(password: str) -> str:
    try:
        return pwd_context.hash(password)
    except Exception as e:
        logger.error("Password hashing failed: %s", str(e))
        raise

# JWT handling
def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    try:
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
        to_encode.update( {"exp": expire} )
        token = jwt.encode( to_encode, SECRET_KEY, algorithm=ALGORITHM )
        return token
    except Exception as e:
        logger.error("Token creation failed: %s", str(e))
        raise

def decode_access_token(token: str):
    try:
        payload = jwt.decode( token, SECRET_KEY, algorithms=[ALGORITHM] )
        return payload
    except JWTError as e:
        logger.warning("Token decoding failed: %s", str(e))
        return None
    except Exception as e:
        logger.error("Unexpected error during token decode: %s", str(e))
        return None