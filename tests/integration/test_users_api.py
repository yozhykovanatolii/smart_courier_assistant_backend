import pytest
from models import User
from security import create_token, get_password_hash
from sqlalchemy import select


@pytest.mark.asyncio
async def test_get_user_success(async_client, db_session):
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
    
    access_token = create_token(token_data = {'sub': str(user.id)}, expires_time_minutes = 30, token_type = 'access')
    response = await async_client.get(
        '/users/me',
        headers={"Authorization": f"Bearer {access_token}"}                      
    )
    assert response.status_code == 200
    data = response.json()
    assert data['email'] == 'couriertest@gmail.com'
    assert data['full_name'] == 'Ivan Ivanovich'
    assert data['phone_number'] == '+380991112233'
    
@pytest.mark.asyncio
async def test_get_user_not_found_returns_404(async_client):
    access_token = create_token(token_data = {'sub': '1'}, expires_time_minutes = 30, token_type = 'access')
    response = await async_client.get(
        '/users/me',
        headers={"Authorization": f"Bearer {access_token}"}                      
    )
    assert response.status_code == 401
    
@pytest.mark.asyncio(loop_scope="session")
async def test_update_user_me_success(async_client, db_session):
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

    access_token = create_token(
        token_data={"sub": str(user.id)},
        expires_time_minutes=30,
        token_type="access",
    )

    update_payload = {
        "full_name": "Ivan Ivanovich",
        "phone_number": "+380509998877",
        "avatar_url": 'https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg',
    }

    response = await async_client.patch(
        "/users/me",
        json=update_payload,
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 204
    user_id = user.id
    db_session.expire_all()
    result = await db_session.execute(select(User).where(User.id == user_id))
    updated_user = result.scalar_one()
    assert updated_user.phone_number == "+380509998877"