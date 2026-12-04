import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from exceptions.access_denied_exception import AccessDeniedException
from exceptions.resource_not_found_exception import OrderNotFoundException, RouteNotFoundException
from schemas.order import OrderInfoSchema, OrderSaveSchema
from schemas.proof_delivery import DeliveryType, OrderDeliveryProofSchema
from services.order_service import OrderService

@pytest.fixture
def order_repository():
    repo = AsyncMock()
    repo.get_order_by_id.return_value = MagicMock(id=1, route_id=10, status="Active")
    return repo

@pytest.fixture
def route_repository():
    repo = AsyncMock()
    repo.get_route_by_id.return_value = MagicMock(id=10, courier_id=99)
    repo.get_today_route_by_courier_id.return_value = MagicMock(id=10, courier_id=99)
    return repo


@pytest.fixture
def confirmation_repository():
    return AsyncMock()


@pytest.fixture
def order_service(order_repository, route_repository, confirmation_repository):
    return OrderService(
        order_repository=order_repository,
        route_repository=route_repository,
        confirmation_repository=confirmation_repository,
    )


@pytest.fixture
def order_save_schema():
    return OrderSaveSchema(
        client_full_name="Іван Іваненко",
        client_phone_number="+380991234567",
        delivery_by=datetime(2026, 12, 3, 15, 0, tzinfo=timezone.utc),
        bottle_quantity=2,
        address="Запоріжжя, вулиця Незалежності України 16",
        latitude=47.8388,
        longitude=35.1396,
    )


async def _call_update(order_service: OrderService):
    await order_service.update_order(user_id=99, order_id=1, order_save=MagicMock(spec=OrderSaveSchema))


async def _call_delete(order_service: OrderService):
    await order_service.delete_order(user_id=99, order_id=1)


async def _call_proof(order_service: OrderService):
    proof = MagicMock(spec=OrderDeliveryProofSchema, delivery_type=DeliveryType.HANDED)
    await order_service.proof_delivery_order(user_id=99, order_id=1, order_delivery_proof=proof)

@pytest.mark.asyncio
@pytest.mark.parametrize("action", [_call_update, _call_delete, _call_proof])
async def test_raises_order_not_found(order_service, order_repository, action):
    order_repository.get_order_by_id.return_value = None
    with pytest.raises(OrderNotFoundException):
        await action(order_service)

@pytest.mark.asyncio
@pytest.mark.parametrize("action", [_call_update, _call_delete, _call_proof])
async def test_raises_route_not_found(order_service, route_repository, action):
    route_repository.get_route_by_id.return_value = None
    with pytest.raises(RouteNotFoundException):
        await action(order_service)

@pytest.mark.asyncio
@pytest.mark.parametrize("action", [_call_update, _call_delete, _call_proof])
async def test_raises_access_denied_for_wrong_courier(order_service, route_repository, action):
    route_repository.get_route_by_id.return_value = MagicMock(id=10, courier_id=777)
    with pytest.raises(AccessDeniedException):
        await action(order_service)

@pytest.mark.asyncio
async def test_get_today_orders_raises_when_no_route(order_service, route_repository):
    route_repository.get_today_route_by_courier_id.return_value = None
    with pytest.raises(RouteNotFoundException):
        await order_service.get_today_orders(user_id=99)

@pytest.mark.asyncio
async def test_get_today_orders_raises_when_no_active_orders(order_service, order_repository):
    order_repository.get_active_orders_by_route_id.return_value = []
    with pytest.raises(OrderNotFoundException):
        await order_service.get_today_orders(user_id=99)

@pytest.mark.asyncio
async def test_get_orders_by_route_id_raises_when_empty(order_service, order_repository):
    order_repository.get_orders_by_route_id.return_value = []
    with pytest.raises(OrderNotFoundException):
        await order_service.get_orders_by_route_id(route_id=10)

@pytest.mark.asyncio
async def test_update_order_success(order_service, order_repository, order_save_schema):
    db_order = MagicMock(
        id=1,
        route_id=10,
        address="Запоріжжя, вулиця Незалежності України 20",
    )
    order_repository.get_order_by_id.return_value = db_order
    await order_service.update_order(user_id=99, order_id=1, order_save=order_save_schema)
    assert db_order.client_full_name == order_save_schema.client_full_name
    assert db_order.client_phone_number == order_save_schema.client_phone_number
    assert db_order.delivery_by == order_save_schema.delivery_by
    assert db_order.bottle_quantity == order_save_schema.bottle_quantity
    assert db_order.address == "Запоріжжя, вулиця Незалежності України 16"
    assert db_order.latitude == order_save_schema.latitude
    assert db_order.longitude == order_save_schema.longitude
    order_repository.update_order.assert_awaited_once_with(db_order)

@pytest.mark.asyncio
async def test_delete_order_success(order_service, order_repository):
    db_order = MagicMock(id=1, route_id=10)
    order_repository.get_order_by_id.return_value = db_order
    await order_service.delete_order(user_id=99, order_id=1)
    order_repository.delete_order.assert_awaited_once_with(db_order)

@pytest.mark.asyncio
async def test_get_today_orders_success(order_service, order_repository, monkeypatch):
    db_orders = [MagicMock(id=1), MagicMock(id=2)]
    expected_orders = [MagicMock(spec=OrderInfoSchema), MagicMock(spec=OrderInfoSchema)]
    order_repository.get_active_orders_by_route_id.return_value = db_orders
    monkeypatch.setattr(OrderInfoSchema, "model_validate", MagicMock(side_effect=expected_orders))
    result = await order_service.get_today_orders(user_id=99)
    assert result == expected_orders

@pytest.mark.asyncio
async def test_get_orders_by_route_id_success(order_service, order_repository, monkeypatch):
    db_orders = [MagicMock(id=1)]
    expected_orders = [MagicMock(spec=OrderInfoSchema)]
    order_repository.get_orders_by_route_id.return_value = db_orders
    monkeypatch.setattr(OrderInfoSchema, "model_validate", MagicMock(side_effect=expected_orders))
    result = await order_service.get_orders_by_route_id(route_id=10)
    assert result == expected_orders

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "delivery_type, expected_status",
    [
        (DeliveryType.FAILED, "Failed"),
        (DeliveryType.HANDED, "Delivered"),
        (DeliveryType.LEFT_AT_DOOR, "Delivered"),
    ],
)
async def test_proof_delivery_order_success(
    order_service, order_repository, confirmation_repository, delivery_type, expected_status
):
    db_order = MagicMock(id=1, route_id=10, status="Active")
    order_repository.get_order_by_id.return_value = db_order
    proof = OrderDeliveryProofSchema(
        empties_collected=3,
        latitude=47.8388,
        longitude=35.1396,
        order_photos_url=["https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg"],
        delivery_type=delivery_type,
    )
    await order_service.proof_delivery_order(user_id=99, order_id=1, order_delivery_proof=proof)
    confirmation_repository.create_delivery_confirmation.assert_awaited_once_with(
        order_id=1,
        empties_collected=3,
        latitude=47.8388,
        longitude=35.1396,
        order_photos_url=["https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg"],
        delivery_type=delivery_type.value,
    )
    assert db_order.status == expected_status
    order_repository.update_order.assert_awaited_once_with(db_order)



