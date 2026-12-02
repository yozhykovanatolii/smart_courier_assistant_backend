import pytest
from models import User
from security import create_token, get_password_hash

@pytest.mark.asyncio
async def test_refresh_token_success(async_client, db_session):
    
    user = User(
        email="couriertest@gmail.com", 
        password=get_password_hash("56passwordA#"),
        full_name='Ivan Ivanovich',
        phone_number='+380991112233',
        avatar_url='https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg',
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    token = create_token(token_data = {'sub': str(user.id)}, expires_time_minutes = 43200, token_type = 'refresh')
    
    response = await async_client.post(
        "/auth/refresh",
        params={"token": token},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    
@pytest.mark.asyncio
async def test_refresh_token_api_invalid_token_returns_error(async_client):
    response = await async_client.post(
        "/auth/refresh",
        params={"token": "invalid.token.here"},
    )
    assert response.status_code == 401