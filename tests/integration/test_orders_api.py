import pytest
import pytest_asyncio
from sqlalchemy import select
from models import User, Order, Route, DeliveryConfirmation
from security import get_password_hash, create_token


@pytest_asyncio.fixture
async def authorized_courier(db_session):
    user = User(
        email="couriertest@gmail.com",
        password=get_password_hash("56passwordA#"),
        full_name="Ivan Ivanovich",
        phone_number="+380991112233",
        avatar_url="https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg",
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()

    access_token = create_token(
        token_data={"sub": str(user.id)}, expires_time_minutes=30, token_type="access"
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
def order_payload():
    return {
        "client_full_name": "Іван Іваненко",
        "client_phone_number": "+380991234567",
        "delivery_by": "2026-12-03T15:00:00",
        "bottle_quantity": 2,
        "address": "Запоріжжя, вулиця Незалежності України 16",
        "latitude": 47.8388,
        "longitude": 35.1396,
    }


@pytest_asyncio.fixture
async def created_order(async_client, authorized_courier, order_payload):
    await async_client.post("/orders", json=order_payload, headers=authorized_courier)
    response = await async_client.get("/orders/today", headers=authorized_courier)
    return response.json()[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("route_already_exists", [False, True])
async def test_add_order_success(
    async_client, db_session, authorized_courier, order_payload, route_already_exists
):
    existing_route_id = None

    if route_already_exists:
        user = await db_session.scalar(select(User))
        route = Route(courier_id=user.id)
        db_session.add(route)
        await db_session.commit()
        existing_route_id = route.id

    response = await async_client.post("/orders", json=order_payload, headers=authorized_courier)
    assert response.status_code == 201

    routes = (await db_session.scalars(select(Route))).all()
    assert len(routes) == 1

    order_in_db = await db_session.scalar(select(Order))
    assert order_in_db is not None
    assert order_in_db.client_full_name == order_payload["client_full_name"]
    assert order_in_db.route_id == (existing_route_id or routes[0].id)


@pytest.mark.asyncio
async def test_get_today_orders_success(async_client, authorized_courier, created_order):
    response = await async_client.get("/orders/today", headers=authorized_courier)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == created_order["id"]


@pytest.mark.asyncio
async def test_get_today_orders_not_found_returns_404(async_client, authorized_courier):
    response = await async_client.get("/orders/today", headers=authorized_courier)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_orders_by_route_id_success(async_client, authorized_courier, created_order):
    route_id = created_order["route_id"]
    response = await async_client.get(f"/orders", params={"route_id": route_id}, headers=authorized_courier)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == created_order["id"]


@pytest.mark.asyncio
async def test_get_orders_by_route_id_not_found_returns_404(async_client, authorized_courier):
    response = await async_client.get("/orders/route/999999", headers=authorized_courier)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_order_success(async_client, db_session, authorized_courier, created_order, order_payload):
    order_id = created_order["id"]
    updated_payload = {
        **order_payload,
        "bottle_quantity": 5,
        "address": "Запоріжжя, вулиця Незалежності України 20",
    }

    response = await async_client.patch(f"/orders/{order_id}", json=updated_payload, headers=authorized_courier)
    assert response.status_code == 200

    db_session.expire_all()
    order_in_db = await db_session.scalar(select(Order).where(Order.id == order_id))
    assert order_in_db.bottle_quantity == 5
    assert order_in_db.address == "Запоріжжя, вулиця Незалежності України 20"


@pytest.mark.asyncio
async def test_update_order_not_found_returns_404(async_client, authorized_courier, order_payload):
    response = await async_client.patch("/orders/999999", json=order_payload, headers=authorized_courier)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_order_success(async_client, db_session, authorized_courier, created_order):
    order_id = created_order["id"]

    response = await async_client.delete(f"/orders/{order_id}", headers=authorized_courier)
    assert response.status_code in (200, 204)

    db_session.expire_all()
    order_in_db = await db_session.scalar(select(Order).where(Order.id == order_id))
    assert order_in_db is None


@pytest.mark.asyncio
async def test_delete_order_forbidden_for_other_courier_returns_403(
    async_client, db_session, created_order
):
    other_courier = User(
        email="othercourier@gmail.com",
        password=get_password_hash("56passwordA#"),
        full_name="Petro Petrov",
        phone_number="+380992223344",
        avatar_url="https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg",
        is_verified=True,
    )
    db_session.add(other_courier)
    await db_session.commit()

    other_token = create_token(
        token_data={"sub": str(other_courier.id)}, expires_time_minutes=30, token_type="access"
    )
    other_headers = {"Authorization": f"Bearer {other_token}"}

    response = await async_client.delete(f"/orders/{created_order['id']}", headers=other_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_proof_delivery_order_success(async_client, db_session, authorized_courier, created_order):
    order_id = created_order["id"]
    proof_payload = {
        "delivery_type": "handed",
        "order_photos_url": ["https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg"],
        "empties_collected": 2,
        "latitude": 47.8388,
        "longitude": 35.1396,
    }

    response = await async_client.patch(
        f"/orders/{order_id}/proof-delivery", json=proof_payload, headers=authorized_courier
    )
    assert response.status_code == 200

    db_session.expire_all()
    order_in_db = await db_session.scalar(select(Order).where(Order.id == order_id))
    assert order_in_db.status == "Delivered"

    confirmation = await db_session.scalar(
        select(DeliveryConfirmation).where(DeliveryConfirmation.order_id == order_id)
    )
    assert confirmation is not None
    assert confirmation.empties_collected == 2


@pytest.mark.asyncio
async def test_proof_delivery_order_not_found_returns_404(async_client, authorized_courier):
    proof_payload = {
        "delivery_type": "handed",
        "order_photos_url": ["https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg"],
        "empties_collected": 2,
        "latitude": 47.8388,
        "longitude": 35.1396,
    }
    response = await async_client.patch("/orders/999999/proof-delivery", json=proof_payload, headers=authorized_courier)
    assert response.status_code == 404
