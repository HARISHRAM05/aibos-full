from pydantic import BaseModel, ConfigDict
from typing import Generic, TypeVar, Optional, Any
from datetime import datetime
import uuid

T = TypeVar("T")

class BaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class APIEnvelope(BaseModel):
    success: bool = True
    data: Optional[Any] = None
    error: Optional[dict] = None
    meta: dict = {}

    @classmethod
    def ok(cls, data: Any, request_id: str = None):
        return cls(
            success=True,
            data=data,
            meta={"request_id": request_id or str(uuid.uuid4()), "timestamp": datetime.utcnow().isoformat(), "version": "v1"}
        )

    @classmethod
    def fail(cls, code: str, message: str, details: dict = None):
        return cls(
            success=False,
            error={"code": code, "message": message, "details": details or {}},
            meta={"timestamp": datetime.utcnow().isoformat(), "version": "v1"}
        )

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int
