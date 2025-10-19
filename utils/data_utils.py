from bson import ObjectId
from datetime import datetime

def serialize_company(company):
    return {
        k: (
            str(v) if isinstance(v, (ObjectId, datetime)) else v
        )
        for k, v in company.items()
    }