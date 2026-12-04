import pytest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from exceptions.access_denied_exception import AccessDeniedException
from exceptions.resource_not_found_exception import RouteNotFoundException
from schemas.order import OrderInfoSchema, OrderOptimizationSchema, RiskyOrderSchema
from schemas.route import RouteAnalysisSchema, RouteInfoSchema, RouteOptimizationSchema, RoutePointSchema, RoutePolylineSchema
from services.route_service import RouteService
from utils import calculate_service, get_delivery_risk_by_eta


@pytest.fixture
def route_repository():
    repo = AsyncMock()
    repo.get_today_route_by_courier_id.return_value = MagicMock(id=10, courier_id=99, recommendation="Test recommandation")
    repo.get_route_by_courier_id.return_value = [MagicMock(id=10)]
    return repo

@pytest.fixture
def order_repository():
    repo = AsyncMock()
    repo.get_active_orders_by_route_id.return_value = [MagicMock(id=1)]
    return repo

@pytest.fixture
def open_route_client():
    client = AsyncMock()
    client.optimize_route.return_value = [
        {"type": "job", "id": 1, "arrival": 100, "location": [35.14, 47.84]}
    ]
    client.get_locations_duration.return_value = [[0, 600], [600, 0]]
    client.get_route_polyne.return_value = [[35.1396, 47.8388], [35.1400, 47.8400]]
    return client

@pytest.fixture
def chat_gpt_client():
    client = AsyncMock()
    client.generate_recommendations.return_value = "Оптимальний маршрут готовий"
    return client

@pytest.fixture
def route_service(route_repository, order_repository, open_route_client, chat_gpt_client):
    return RouteService(
        route_repository=route_repository,
        order_repository=order_repository,
        open_route_client=open_route_client,
        chat_gpt_client=chat_gpt_client,
    )
    
def _make_order_schema(order_id: int = 1, delivery_risk: str = "On time") -> OrderOptimizationSchema:
    return OrderOptimizationSchema(
        id=order_id,
        latitude=47.84,
        longitude=35.14,
        delivery_by=datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc),
        bottle_quantity=2,
        delivery_risk=delivery_risk,
        planned_eta=datetime(2026, 12, 4, 14, 0, tzinfo=timezone.utc),
        order_index=0,
    )

@pytest.mark.parametrize(
    "eta, delivery_by, expected_risk",
    [
        (datetime(2026, 12, 4, 12, 0), datetime(2026, 12, 4, 12, 10), "On time"),
        (datetime(2026, 12, 4, 12, 0), datetime(2026, 12, 4, 12, 5), "On time"),
        (datetime(2026, 12, 4, 12, 0), datetime(2026, 12, 4, 12, 4), "At risk"),
        (datetime(2026, 12, 4, 12, 0), datetime(2026, 12, 4, 12, 0), "At risk"),
        (datetime(2026, 12, 4, 12, 0), datetime(2026, 12, 4, 11, 59), "Delayed"),
    ],
)
def test_get_delivery_risk_by_eta(eta, delivery_by, expected_risk):
    assert get_delivery_risk_by_eta(eta, delivery_by) == expected_risk


@pytest.mark.parametrize(
    "bottle_quantity, expected_seconds",
    [
        (1, 120),
        (2, 120),
        (3, 170),
        (4, 170),
        (5, 220),
    ],
)
def test_calculate_service(bottle_quantity, expected_seconds):
    assert calculate_service(bottle_quantity) == expected_seconds
    
@pytest.mark.asyncio
async def test_optimize_route_raises_when_no_route(route_service, route_repository):
    route_repository.get_today_route_by_courier_id.return_value = None
    optimization_data = MagicMock(spec=RouteOptimizationSchema)

    with pytest.raises(AccessDeniedException):
        await route_service.optimize_route(courier_id=99, route_optimization=optimization_data)

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "eta_results, should_reoptimize",
    [
        ([{"id": 1, "delivery_risk": "Delayed"}, {"id": 2, "delivery_risk": "On time"}], False),
        ([{"id": 1, "delivery_risk": "Delayed"}, {"id": 2, "delivery_risk": "Delayed"}], True),
    ],
)
async def test_optimize_route_eta_and_reoptimization_threshold(
    route_service, order_repository, open_route_client, monkeypatch, eta_results, should_reoptimize
):
    optimization_data = RouteOptimizationSchema(
        courier_latitude=47.83,
        courier_longitude=35.13,
        orders=[_make_order_schema(order_id=1), _make_order_schema(order_id=2)],
    )
    monkeypatch.setattr("services.route_service.calculate_eta_by_duration", lambda durations, orders: eta_results)
    monkeypatch.setattr(OrderInfoSchema, "model_validate", MagicMock(return_value=MagicMock(spec=OrderInfoSchema)))

    await route_service.optimize_route(courier_id=99, route_optimization=optimization_data)

    open_route_client.get_locations_duration.assert_awaited_once()
    if should_reoptimize:
        open_route_client.optimize_route.assert_awaited_once()
    else:
        open_route_client.optimize_route.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_courier_routes_success(route_service, route_repository, monkeypatch):
    expected_routes = [MagicMock(spec=RouteInfoSchema)]
    monkeypatch.setattr(RouteInfoSchema, "model_validate", MagicMock(side_effect=expected_routes))

    result = await route_service.get_courier_routes(courier_id=99)

    assert result == expected_routes

@pytest.mark.asyncio
async def test_get_courier_routes_raises_when_empty(route_service, route_repository):
    route_repository.get_route_by_courier_id.return_value = []

    with pytest.raises(RouteNotFoundException):
        await route_service.get_courier_routes(courier_id=99)

@pytest.mark.asyncio
async def test_analyze_route_success(route_service, route_repository, chat_gpt_client):
    db_route = route_repository.get_today_route_by_courier_id.return_value
    analysis_data = RouteAnalysisSchema(
        language_code="uk",
        total_orders=5,
        risky_orders=[
            RiskyOrderSchema(
                id=1,
                address="Запоріжжя, вулиця Незалежності України 16",
                delivery_risk="Delayed",
                delay_minutes=15,
                position_in_route=2,
            )
        ],
    )

    result = await route_service.analyze_route(courier_id=99, route_analysis=analysis_data)

    chat_gpt_client.generate_recommendations.assert_awaited_once()
    assert db_route.recommendation == "Оптимальний маршрут готовий"
    route_repository.update_route.assert_awaited_once_with(db_route)
    assert result == "Оптимальний маршрут готовий"

@pytest.mark.asyncio
async def test_analyze_route_raises_when_no_route(route_service, route_repository):
    route_repository.get_today_route_by_courier_id.return_value = None
    analysis_data = MagicMock(spec=RouteAnalysisSchema)

    with pytest.raises(AccessDeniedException):
        await route_service.analyze_route(courier_id=99, route_analysis=analysis_data)

@pytest.mark.asyncio
async def test_get_route_today_recommendation_success(route_service):
    result = await route_service.get_route_today_recommendation(courier_id=99)
    assert result == "Test recommandation"

@pytest.mark.asyncio
async def test_get_route_today_recommendation_raises_when_no_route(route_service, route_repository):
    route_repository.get_today_route_by_courier_id.return_value = None

    with pytest.raises(RouteNotFoundException):
        await route_service.get_route_today_recommendation(courier_id=99)

@pytest.mark.asyncio
async def test_get_route_polyline_swaps_coordinates_and_returns_schema(route_service, open_route_client):
    input_schema = RoutePolylineSchema(
        route_points=[
            RoutePointSchema(latitude=47.8388, longitude=35.1396),
            RoutePointSchema(latitude=47.8400, longitude=35.1400),
        ]
    )

    result = await route_service.get_route_polyline(input_schema)

    open_route_client.get_route_polyne.assert_awaited_once_with(
        [[35.1396, 47.8388], [35.1400, 47.8400]]
    )
    assert isinstance(result, RoutePolylineSchema)
    assert result.route_points[0].latitude == 47.8388
    assert result.route_points[0].longitude == 35.1396
