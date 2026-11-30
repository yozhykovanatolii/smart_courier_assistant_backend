from exceptions.access_denied_exception import AccessDeniedException
from exceptions.resource_not_found_exception import OrderNotFoundException, RouteNotFoundException
from repositories.delivery_confirmation_repository import DeliveryConfirmationRepository
from repositories.order_repository import OrderRepository
from repositories.route_repository import RouteRepository
from schemas.order import OrderSaveSchema, OrderInfoSchema
from schemas.proof_delivery import DeliveryType, OrderDeliveryProofSchema

class OrderService:
    def __init__(self, route_repository: RouteRepository, order_repository: OrderRepository, confirmation_repository: DeliveryConfirmationRepository):
        self.__route_repository = route_repository
        self.__order_repository = order_repository
        self.__confirmation_repository = confirmation_repository
        
    async def add_order(self, user_id: int, order_save: OrderSaveSchema):
        db_route = await self.__route_repository.get_today_route_by_courier_id(user_id)
        if db_route is None:
            db_route = await self.__route_repository.create_route(user_id)
        await self.__order_repository.create_order(db_route.id, order_save)
        
    async def update_order(self, user_id: int, order_id: int, order_save: OrderSaveSchema):
        db_order = await self.__order_repository.get_order_by_id(order_id)
        if db_order is None:
            raise OrderNotFoundException()
        db_route = await self.__route_repository.get_route_by_id(db_order.route_id)
        if db_route is None:
            raise RouteNotFoundException()
        if db_route.courier_id != user_id:
            raise AccessDeniedException()
        
        for key, value in order_save.model_dump().items():
            setattr(db_order, key, value)
            
        await self.__order_repository.update_order(db_order)
        
    async def delete_order(self, user_id: int, order_id: int):
        db_order = await self.__order_repository.get_order_by_id(order_id)
        if db_order is None:
            raise OrderNotFoundException()
        db_route = await self.__route_repository.get_route_by_id(db_order.route_id)
        if db_route is None:
            raise RouteNotFoundException()
        if db_route.courier_id != user_id:
            raise AccessDeniedException()
        await self.__order_repository.delete_order(db_order)
        
    async def get_today_orders(self, user_id: int):
        db_route = await self.__route_repository.get_today_route_by_courier_id(user_id)
        if db_route is None:
            raise RouteNotFoundException()
        db_orders = await self.__order_repository.get_active_orders_by_route_id(db_route.id)
        if not db_orders:
            raise OrderNotFoundException()
        return [OrderInfoSchema.model_validate(db_order) for db_order in db_orders]
    
    async def get_orders_by_route_id(self, route_id: int):
        db_orders = await self.__order_repository.get_orders_by_route_id(route_id)
        if not db_orders:
            raise OrderNotFoundException()
        return [OrderInfoSchema.model_validate(db_order) for db_order in db_orders]
    
    async def proof_delivery_order(self, user_id: int, order_id: int, order_delivery_proof: OrderDeliveryProofSchema):
        db_order = await self.__order_repository.get_order_by_id(order_id)
        if db_order is None:
            raise OrderNotFoundException()
        db_route = await self.__route_repository.get_route_by_id(db_order.route_id)
        if db_route is None:
            raise RouteNotFoundException()
        if db_route.courier_id != user_id:
            raise AccessDeniedException()
        is_failed = order_delivery_proof.delivery_type == DeliveryType.FAILED
        new_order_status = "Failed" if is_failed else "Delivered"
        db_order.status = new_order_status
        await self.__confirmation_repository.create_delivery_confirmation(
            order_id=order_id,
            empties_collected=order_delivery_proof.empties_collected,
            latitude=order_delivery_proof.latitude,
            longitude=order_delivery_proof.longitude,
            order_photos_url=order_delivery_proof.order_photos_url,
            delivery_type=order_delivery_proof.delivery_type.value,
        )
        await self.__order_repository.update_order(db_order)
        
        
        
        