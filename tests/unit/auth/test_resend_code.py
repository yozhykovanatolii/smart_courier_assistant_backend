import pytest
from unittest.mock import AsyncMock, MagicMock
from exceptions.authentication_exception import UserNotFoundException
from exceptions.bad_request_exception import EmailAlreadyVerifiedException
from security import get_password_hash
from services.otp_service import OtpService


@pytest.fixture
def mock_otp_repository():
    return AsyncMock()

@pytest.fixture
def mock_user_repository():
    return AsyncMock()

@pytest.fixture
def otp_service(mock_otp_repository, mock_user_repository):
    return OtpService(
        otp_repository=mock_otp_repository,
        user_repository=mock_user_repository,
    )
    
@pytest.mark.asyncio
async def test_resend_code_success(otp_service, mock_user_repository):
    email = 'user228@gmail.com'
    raw_password = "56passwordA#"
    fake_user = MagicMock(
        id=1, password=get_password_hash(raw_password), is_verified=False,
    )
    mock_user_repository.get_user_by_email.return_value = fake_user
    result = await otp_service.resend_otp(email)
    assert isinstance(result, str)
    
@pytest.mark.asyncio
async def test_resend_code_user_not_found(otp_service, mock_user_repository):
    email = 'user228@gmail.com'
    mock_user_repository.get_user_by_email.return_value = None
    with pytest.raises(UserNotFoundException):
        await otp_service.resend_otp(email)
    
@pytest.mark.asyncio
async def test_resend_code_email_verified(otp_service, mock_user_repository):
    email = 'user228@gmail.com'
    raw_password = "56passwordA#"
    fake_user = MagicMock(
        id=1, password=get_password_hash(raw_password), is_verified=True,
    )
    mock_user_repository.get_user_by_email.return_value = fake_user
    with pytest.raises(EmailAlreadyVerifiedException):
        await otp_service.resend_otp(email)