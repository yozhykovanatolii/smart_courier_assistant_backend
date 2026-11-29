from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class DeliveryType(str, Enum):
    HANDED = "handed"
    LEFT_AT_DOOR = "left_at_door"
    FAILED = "failed"
    
class OrderDeliveryProofSchema(BaseModel):
    delivery_type: DeliveryType
    order_photos_url: list[str] = Field(min_length=1)
    empties_collected: int = Field(ge=0)
    latitude: float
    longitude: float
    
    
class ProofDeliveryInfoSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    order_id: int
    delivery_type: str
    empties_collected: int
    latitude: float
    longitude: float
    order_photos_url: list[str]
    confirmed_at: datetime