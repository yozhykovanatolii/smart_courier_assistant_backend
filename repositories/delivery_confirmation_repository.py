from sqlalchemy.ext.asyncio import AsyncSession
from models import DeliveryConfirmation

class DeliveryConfirmationRepository:
    def __init__(self, db: AsyncSession):
        self.__db = db
        
    async def create_delivery_confirmation(self, order_id: int, delivery_type: str, empties_collected: int, latitude: float, longitude: float, order_photos_url: list[str] | None = None):
        db_confirmation = DeliveryConfirmation(
            order_id=order_id,
            delivery_type=delivery_type,
            empties_collected=empties_collected,
            latitude=latitude,
            longitude=longitude,
            order_photos_url=order_photos_url,
        )
        self.__db.add(db_confirmation)
        await self.__db.commit()