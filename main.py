from fastapi import FastAPI
from routers.auth_router import router as auth_router
from routers.user_router import router as user_router
from routers.company_router import router as company_router
from routers.case_router import router as case_router
from routers.token_router import router as token_router
from routers.audit_router import router as audit_router
from routers.role_router import router as role_router
from routers.plan_router import plan_router
from utils.logging_config import setup_logger
from fastapi.middleware.cors import CORSMiddleware
import os
from contextlib import asynccontextmanager
from core import database as db  #triggers connection check on app startup
from core.config import settings

logger = setup_logger(__name__)

logger.info("IamAPI app initializing...")

# Confirm DB connection is present
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Database...")
    await db.verify_db_connection()
    logger.info("DB Initialization complete.")
    yield

origins = settings.ALLOWED_ORIGINS

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
logger.info("Registering routes")
app.include_router(auth_router, prefix="/iam/auth")
app.include_router(user_router, prefix="/iam/user", tags=["users"])
app.include_router(company_router, prefix="/iam/company", tags=["companies"])
app.include_router(case_router, prefix="/iam/case", tags=["cases"])
app.include_router(token_router, prefix="/iam/token", tags=["tokens"])
app.include_router(audit_router, prefix="/iam/audit", tags=["audits"])
app.include_router(role_router, prefix="/iam/role", tags=["roles"])
app.include_router(plan_router, prefix="/iam/plan", tags=["plans"])
logger.info("Routes registered")

# Root endpoint
@app.get("/")
def root():
    logger.info(f"message{os.getenv('APP_NAME', 'IAM API')} is running")
    return {"message": f"{os.getenv('APP_NAME', 'IAM API')} is running"}

logger.info("IamAPI app initializing completed")