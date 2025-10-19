# IAM API

The IAM API is a FastAPI-based microservice that provides authentication, user management, company access control, token storage, case tracking, and audit logging for healthcare and business applications.

---

## 🚀 Features
- JWT-based login and authentication
- User registration and profile retrieval
- Company CRUD management
- Case tracking with tagging and ownership
- Token storage for security auditing
- Audit logging for traceability
- MongoDB integration
- Rotating log file system

---

## 📦 Project Structure
```
iam-api/
├── entity/            # Data models and MongoDB logic
├── routers/           # FastAPI route definitions
├── core/              # DB and config helpers
├── utils/             # Logging configuration
├── logs/              # Log file output
├── .env               # Environment variables
├── main.py            # FastAPI app entrypoint
├── requirements.txt   # Dependencies
```

---

## ⚙️ Environment Variables (`.env`)
```
JWT_SECRET_KEY=supersecretkey
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALGORITHM=HS256
MONGO_URL=mongodb://localhost:27017
MONGO_DB=iam
LOG_LEVEL=DEBUG
LOG_FILE_PATH=logs/iam_api.log
LOG_MAX_SIZE_MB=5
LOG_BACKUP_COUNT=3
APP_NAME=IAM API
APP_VERSION=1.0
APP_PORT=8001
APP_HOST=0.0.0.0
TOKEN_URL=/auth/iam/tokenlogin
```

---

## ▶️ Running the App
```bash
uvicorn main:app --reload
```

---

## 🔑 Authentication
Use `/auth/iam/tokenlogin` to obtain a JWT.
Add it as a Bearer token in the `Authorization` header when accessing protected routes.

---

## 📬 Endpoints
| Path               | Description              | Auth Required |
|--------------------|--------------------------|----------------|
| `/auth/iam/tokenlogin` | Login with credentials   | ❌              |
| `/user/register`      | Register new user        | ❌              |
| `/user/profile`       | View current user info   | ✅              |
| `/secure/companies`   | Company CRUD             | ✅              |
| `/secure/cases`       | Case create/read         | ✅              |
| `/secure/tokens`      | Token storage/read       | ✅              |
| `/secure/audit`       | Log audit entries        | ✅              |

---

## 🧪 Testing
Use [Postman](https://postman.com) or similar REST clients to authenticate and test endpoints using the included Bearer JWT.

---

## 📄 License
MIT License (c) 2025 Carealytica
