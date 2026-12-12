import pytest
from unittest.mock import AsyncMock, MagicMock
from exceptions.authentication_exception import TokenTypeException, UserNotFoundException
from schemas.token import TokenSchema
from security import create_token, get_password_hash
from services.auth_service import AuthService


@pytest.fixture
def mock_user_repository():
    return AsyncMock()

@pytest.fixture
def auth_service(mock_user_repository):
    return AuthService(user_repository=mock_user_repository)


@pytest.mark.asyncio
async def test_refresh_token_success(auth_service, mock_user_repository):
    fake_user = MagicMock(
        id=1, password=get_password_hash("56passwordA#"), is_verified=True
    )
    token = create_token(token_data = {'sub': '1'}, expires_time_minutes = 43200, token_type = 'refresh')
    mock_user_repository.get_user_by_id.return_value = fake_user
    result = await auth_service.refresh_token(token)
    assert isinstance(result, TokenSchema)
    assert isinstance(result.access_token, str)
    mock_user_repository.get_user_by_id.assert_awaited_once_with(1)
    
@pytest.mark.asyncio
async def test_refresh_token_wrong_type_raises_exception(auth_service, mock_user_repository):
    token = create_token(token_data = {'sub': '1'}, expires_time_minutes = 43200, token_type = 'access')
    with pytest.raises(TokenTypeException):
        await auth_service.refresh_token(token)
        
@pytest.mark.asyncio
async def test_refresh_token_user_not_found_raises_exception(auth_service, mock_user_repository):
    token = create_token(token_data = {'sub': '1'}, expires_time_minutes = 43200, token_type = 'refresh')
    mock_user_repository.get_user_by_id.return_value = None
    with pytest.raises(UserNotFoundException):
        await auth_service.refresh_token(token)