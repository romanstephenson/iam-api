from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from datetime import timedelta, datetime, timezone
from entity.token_model import TokenEntry, write_token
from entity.user_model import UserCreate, create_user
from auth.auth_handler import verify_password, create_access_token, decode_access_token
from core.database import db, assert_db_alive
from utils.logging_config import setup_logger
from core.config import settings
from bson import ObjectId, errors

logger = setup_logger(__name__)

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(settings.TOKEN_URL)

@router.post("/tokenlogin")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), request: Request = None):
    
    await assert_db_alive()
    try:
        
        username = form_data.username
        password = form_data.password

        logger.info("Login attempt for user: %s", username)

        user = await db.users.find_one({"username": username})
        if not user:
            logger.warning("User not found: %s", username)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        if not verify_password(password, user["password_hash"]):
            logger.warning("Invalid password for user: %s", username)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        access_token_expires = timedelta(minutes=30)

        # Fetch role info for token
        role = await db.roles.find_one({"_id": ObjectId(user["role_id"])})
        company_id = str(user["company_id"]) if user.get("company_id") else None

        access_token = create_access_token(
            data={"sub": username, "role": role["name"], "company_id": company_id},
            expires_delta=access_token_expires
            )

        # Capture metadata
        user_agent = request.headers.get("user-agent", "unknown")
        ip_address = request.client.host if request.client else "unknown"
        expires_at = datetime.now(timezone.utc) + access_token_expires

        token_entry = TokenEntry(
            user_id=str(user["_id"]),
            token=access_token,
            user_agent={"details": user_agent},
            ip_address=ip_address,
            expires_at=expires_at,
            revoked=False
        )

        await write_token(token_entry)
        logger.info("Token issued and logged for user: %s", username)

        return {"access_token": access_token, "token_type": "bearer"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Unexpected error during login: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")
    
    
@router.post("/logout")
async def logout(token: str = Depends(oauth2_scheme)):
    await assert_db_alive()
    try:
        payload = decode_access_token(token)
        if not payload:
            logger.error(f"Token: '{payload}' is invalid")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

        # Check if token is expired based on DB value
        logger.info("Checking if IAM issued this token....")
        token_doc = await db.tokens.find_one({"token": token})
        if not token_doc:
            logger.warning("Token not found in DB for logout")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Token not found")

        logger.info("Checking if token is expired....")
        expires_at = token_doc.get("expires_at")
        if expires_at:
            now_utc = datetime.now(timezone.utc)
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if now_utc > expires_at:
                logger.info("Token already expired. Nothing to revoke.")
                return {"message": "Token already expired"}

        await db.tokens.update_one(
            {"token": token},
            {"$set": {"revoked": True, "expires_at": datetime.now(timezone.utc)}}
        )

        logger.info("Token successfully invalidated")
        return {"message": "Logged out successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error during logout: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")

@router.post("/register")
async def register(user: UserCreate):
    await assert_db_alive()

    # Validate role_id and company_id as ObjectIds
    try:
        user.username = user.username.lower()
        user.email = user.email.lower()

        logger.info("Registration attempt for user: %s", user.username)

        # Validate role_id if it exists and is expected to be an ObjectId
        if hasattr(user, "role_id") and user.role_id:
            try:
                user.role_id = ObjectId(user.role_id)
            except errors.InvalidId:
                raise HTTPException(status_code=400, detail="Invalid role ID format")
            
        role_doc = await db.roles.find_one({"_id": user.role_id})
        if not role_doc:
            raise HTTPException(status_code=400, detail="Role does not exist")
            
        if user.company_id:
            try:
                user.company_id = ObjectId(user.company_id)
            except errors.InvalidId:
                raise HTTPException(status_code=400, detail="Invalid company ID format")
            
            company_doc = await db.companies.find_one({"_id": user.company_id})
            if not company_doc:
                raise HTTPException(status_code=400, detail="Company does not exist")
            
        # Optional platform flag
        if role_doc["name"] == "iam_admin":
            user.platform_user = True

        new_user = await create_user(user)

        if new_user == "MISSING_COMPANY":
            logger.warning("Business user missing company_id: %s", user.username)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Business users must be linked to a company.")

        if not new_user:
            logger.warning("User already exists: %s", user.username)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"User already exists: {user.username}")

        logger.info("User registered successfully: %s", user.username)
        return {"message": "User registered successfully", "username": user.username}
    
    except HTTPException:
        raise

    except Exception as e:
        logger.error("Unexpected error during registration: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")


@router.post("/validate")
async def validate_token(token: str = Depends(oauth2_scheme)):
    await assert_db_alive()

    try:


        payload = decode_access_token(token)

        logger.info(f"Beginning token validation for: {payload}")
        if not payload:
            logger.error(f"Token is invalid: {payload}")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

        logger.info(f"Checking if IAM issued this token..")
        token_doc = await db.tokens.find_one({"token": token})
        if not token_doc:
            logger.error("Sorry, I didn't issue this token. Please register then login to get a token.")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token not found")
        logger.info(f"Yes, IAM issued this token")

        logger.info(f"Checking if the token was revoked...")
        if token_doc.get("revoked") is True:
            logger.error(f"Sorry, this token as revoked")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has been revoked, login again")
        logger.info(f"Token was not revoked.")

        logger.info(f"Checking if token is expired...")
        expires_at = token_doc.get("expires_at")
        if expires_at:
            now_utc = datetime.now(timezone.utc)
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=timezone.utc)
            if now_utc > expires_at:
                logger.error(f"Token expired at: {expires_at}")
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
        logger.info("Token not expired. Returning validation info.")
        
        return {
            "username": payload.get("sub"),
            "company_id": payload.get("company_id"),
            "role": payload.get("role")
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error during validate: %s", str(e))
        raise HTTPException(status_code=500, detail="Internal Server Error")