"""
通知相关 Pydantic Schema
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class NotificationResponse(BaseModel):
    """通知响应"""
    id: uuid.UUID
    title: str
    body: Optional[str] = None
    status: str
    intelligence_id: Optional[uuid.UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}
