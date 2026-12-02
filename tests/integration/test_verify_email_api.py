import pytest
from models import User
from security import get_password_hash


@pytest.mark.asyncio()
async def test_verify_email_success(
    async_client, db_session, test_redis, mock_send_email
):
    await async_client.post(
        "/auth/register",
        json={
            "email": "user228@gmail.com",
            "password": "56narutoA#",
            "full_name": "Ivan Kovalenko",
            "phone_number": "+380991112233",
        },
    )
    otp_code = mock_send_email.call_args.kwargs["otp_code"]

    response = await async_client.post(
        "/auth/verify-email",
        json={"email": "user228@gmail.com", "code": otp_code},
    )
    assert response.status_code == 200
    from sqlalchemy import select

    result = await db_session.execute(
        select(User).where(User.email == "user228@gmail.com")
    )
    user = result.scalar_one()
    assert user.is_verified is True
    assert await test_redis.keys("*") == []

@pytest.mark.asyncio()
async def test_verify_email_wrong_code_returns_error(
    async_client, db_session
):
    user = User(
        email="user228@gmail.com",
        password=get_password_hash("56narutoA#"),
        full_name="Oleg Koval",
        phone_number="+380991112233",
        avatar_url="https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg",
        is_verified=False,
    )
    db_session.add(user)
    await db_session.commit()
    response = await async_client.post(
        "/auth/verify-email",
        json={"email": "user228@gmail.com", "code": "000000"},
    )
    assert response.status_code == 400
