import pytest
from models import User
from security import get_password_hash


@pytest.mark.asyncio
async def test_resend_code_api_success(
    async_client, db_session, mock_send_email
):
    user = User(
        email="user228@gmail.com",
        password=get_password_hash("56passwordA#"),
        full_name="Ivan Ivanovich",
        phone_number="+380991112233",
        avatar_url="https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg",
        is_verified=False,
    )
    db_session.add(user)
    await db_session.commit()

    response = await async_client.post(
        "/auth/resend-code",
        json={"email": "user228@gmail.com"},
    )
    assert response.status_code == 200
    assert response.json() == {"message": "Verification code has been resent"}

    mock_send_email.assert_awaited_once()
    call_kwargs = mock_send_email.call_args.kwargs
    assert isinstance(call_kwargs["otp_code"], str)


@pytest.mark.asyncio
async def test_resend_code_api_already_verified_returns_error(
    async_client, db_session, mock_send_email
):
    user = User(
        email="oleg228@gmail.com",
        password=get_password_hash("56narutoA#"),
        full_name="Oleg Koval",
        phone_number="+380501112233",
        avatar_url="https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg",
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    response = await async_client.post(
        "/auth/resend-code",
        json={"email": "oleg228@gmail.com"},
    )
    assert response.status_code == 400
    mock_send_email.assert_not_awaited()
