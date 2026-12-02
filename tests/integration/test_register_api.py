from unittest.mock import AsyncMock
import pytest
from sqlalchemy import select
from models import User
from security import get_password_hash
from taskiq_app import send_email_letter


@pytest.fixture
def mock_send_email(monkeypatch):
    mock_kiq = AsyncMock()
    monkeypatch.setattr(send_email_letter, "kiq", mock_kiq)
    return mock_kiq


@pytest.mark.asyncio(loop_scope="session")
async def test_register_success(async_client, db_session, mock_send_email):
    raw_password = "56passwordA#"
    payload = {
        "email": "user228@gmail.com",
        "password": raw_password,
        "full_name": "Ivan Ivanovich",
        "phone_number": "+380991112233",
    }
    response = await async_client.post("/auth/register", json=payload)
    assert response.status_code == 201
    assert response.json() == {
        "message": (
            "Success registration. Verification code has been sent to your"
            " email"
        )
    }

    result = await db_session.execute(
        select(User).where(User.email == "user228@gmail.com")
    )
    created_user = result.scalar_one_or_none()

    assert created_user is not None
    assert created_user.full_name == "Ivan Ivanovich"
    assert created_user.phone_number == "+380991112233"
    assert created_user.password != raw_password
    assert created_user.is_verified is False
    mock_send_email.assert_awaited_once()
    call_kwargs = mock_send_email.call_args.kwargs
    assert call_kwargs["recipient_email"] == "user228@gmail.com"
    assert isinstance(call_kwargs["otp_code"], str)


@pytest.mark.asyncio(loop_scope="session")
async def test_register_already_verified_email_returns_error(
    async_client, db_session, mock_send_email
):
    raw_password = "56passwordA#"
    existing_user = User(
        email="user228@gmail.com",
        password=get_password_hash(raw_password),
        full_name="Ivan Ivanovich",
        phone_number="+380991112233",
        avatar_url='https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg',
        is_verified=True,
    )
    db_session.add(existing_user)
    await db_session.commit()

    response = await async_client.post(
        "/auth/register",
        json={
            "email": "user228@gmail.com",
            "password": raw_password,
            "full_name": "Іван Іванович",
            "phone_number": "+380991112233",
        },
    )
    assert response.status_code == 409
    mock_send_email.assert_not_awaited()

