import pytest
from models import User
from security import get_password_hash

@pytest.mark.asyncio
async def test_login_success(async_client, db_session):
    raw_password = "56passwordA#"
    email = "couriertest@gmail.com"
    user = User(
        email=email, 
        password=get_password_hash(raw_password),
        full_name='Ivan Ivanovich',
        phone_number='+380991112233',
        avatar_url='https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg',
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    
    response = await async_client.post('/auth/login', json={'email': email, 'password': raw_password})
    assert response.status_code == 200
    
    data = response.json()
    assert 'access_token' in data
    assert 'refresh_token' in data
    
@pytest.mark.asyncio
async def test_login_user_not_found_returns_404(async_client):
    response = await async_client.post(
        "/auth/login", 
        json={"email": "nobody@gmail.com", "password": "56passwordA#"},
    )
    assert response.status_code == 401