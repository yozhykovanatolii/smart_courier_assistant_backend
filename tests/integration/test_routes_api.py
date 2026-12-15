import pytest
import pytest_asyncio
from datetime import datetime
from sqlalchemy import select
from models import User, Route, Order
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
    headers = {"Authorization": f"Bearer {access_token}"}
    return user, headers

@pytest_asyncio.fixture
async def today_route_with_order(db_session, authorized_courier):
    user, _ = authorized_courier
    route = Route(courier_id=user.id, recommendation="Початкова рекомендація")
    db_session.add(route)
    await db_session.flush()

    order = Order(
        route_id=route.id,
        client_full_name="Іван Іваненко",
        client_phone_number="+380991234567",
        delivery_by=datetime(2026, 12, 4, 18, 0),
        bottle_quantity=2,
        address="Запоріжжя, вулиця Незалежності України 16",
        latitude=47.8388,
        longitude=35.1396,
        status="Active",
    )
    db_session.add(order)
    await db_session.commit()
    return route, order

@pytest.mark.asyncio
async def test_get_courier_routes_success(async_client, authorized_courier, today_route_with_order):
    _, headers = authorized_courier
    route, _ = today_route_with_order

    response = await async_client.get("/routes", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == route.id

@pytest.mark.asyncio
async def test_get_courier_routes_not_found_returns_404(async_client, authorized_courier):
    _, headers = authorized_courier

    response = await async_client.get("/routes", headers=headers)
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_optimize_today_route_success(
    async_client, db_session, authorized_courier, today_route_with_order, mock_open_route_client
):
    _, headers = authorized_courier
    _, order = today_route_with_order
    order_id = order.id

    mock_open_route_client.optimize_route.return_value = [
        {"type": "job", "id": order.id, "arrival": 300, "location": [35.1396, 47.8388]}
    ]

    payload = {
        "courier_latitude": 47.8300,
        "courier_longitude": 35.1300,
        "orders": [
            {
                "id": order.id,
                "latitude": 47.8388,
                "longitude": 35.1396,
                "delivery_by": "2026-12-04T18:00:00Z",
                "bottle_quantity": 2,
                "delivery_risk": "Unknown",
                "planned_eta": "2026-12-04T15:00:00Z",
                "order_index": 0,
            }
        ],
    }

    response = await async_client.post("/routes/today/optimize", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == order.id

    db_session.expire_all()
    updated_order = await db_session.scalar(select(Order).where(Order.id == order_id))
    assert updated_order.delivery_risk != "Unknown"

@pytest.mark.asyncio
async def test_optimize_today_route_without_route_returns_403(async_client, authorized_courier):
    _, headers = authorized_courier
    payload = {
        "courier_latitude": 47.8300,
        "courier_longitude": 35.1300,
        "orders": [],
    }
    response = await async_client.post("/routes/today/optimize", json=payload, headers=headers)
    assert response.status_code == 403

@pytest.mark.asyncio
async def test_analyze_today_route_success(
    async_client, db_session, authorized_courier, today_route_with_order
):
    _, headers = authorized_courier
    route, order = today_route_with_order
    route_id = route.id

    payload = {
        "language_code": "uk",
        "total_orders": 1,
        "risky_orders": [
            {
                "id": order.id,
                "address": "Запоріжжя, вулиця Незалежності України 16",
                "delivery_risk": "Delayed",
                "delay_minutes": 10,
                "position_in_route": 1,
            }
        ],
    }

    response = await async_client.post("/routes/today/analysis", json=payload, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"recommendation": "Рекомендуємо почати з вулиці Незалежності України"}

    db_session.expire_all()
    updated_route = await db_session.scalar(select(Route).where(Route.id == route_id))
    assert updated_route.recommendation == "Рекомендуємо почати з вулиці Незалежності України"

@pytest.mark.asyncio
async def test_analyze_today_route_without_route_returns_403(async_client, authorized_courier):
    _, headers = authorized_courier
    payload = {"language_code": "uk", "total_orders": 0, "risky_orders": []}
    response = await async_client.post("/routes/today/analysis", json=payload, headers=headers)
    assert response.status_code == 403

@pytest.mark.asyncio
async def test_get_today_route_recommendation_success(
    async_client, authorized_courier, today_route_with_order
):
    _, headers = authorized_courier
    response = await async_client.get("/routes/today/recommendation", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"recommendation": "Початкова рекомендація"}

@pytest.mark.asyncio
async def test_get_today_route_recommendation_not_found_returns_404(async_client, authorized_courier):
    _, headers = authorized_courier
    response = await async_client.get("/routes/today/recommendation", headers=headers)
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_get_route_polyline_success(async_client):
    payload = {
        "route_points": [
            {"latitude": 47.8388, "longitude": 35.1396},
            {"latitude": 47.8400, "longitude": 35.1400},
        ]
    }
    response = await async_client.post("/routes/today/polyline", json=payload)
    assert response.status_code == 200
    assert response.json() == payload
