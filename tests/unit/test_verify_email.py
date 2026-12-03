import pytest
from unittest.mock import AsyncMock
from exceptions.bad_request_exception import InvalidOtpException
from schemas.otp_code import VerifyEmailSchema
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
async def test_verify_email_success(otp_service, mock_otp_repository, mock_user_repository):
    email = 'user228@gmail.com'
    code = '846843'
    mock_otp_repository.consume_opt_code.return_value = '846843'
    await otp_service.verify_otp(email, code)
    mock_user_repository.update_user_verification_status.assert_awaited_once_with(email)
    
    
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "stored_code, input_code",
    [
        (None, "123456"),
        ("123456", "999999"),
        ("123456", ""),
    ],   
)
async def test_verify_otp_invalid_raises_exception(
    otp_service, 
    mock_otp_repository, 
    mock_user_repository, 
    stored_code,
    input_code,
):
    mock_otp_repository.consume_opt_code.return_value = stored_code
    with pytest.raises(InvalidOtpException):
        await otp_service.verify_otp('user228@gmail.com', input_code)
    mock_user_repository.update_user_verification_status.assert_not_awaited()
