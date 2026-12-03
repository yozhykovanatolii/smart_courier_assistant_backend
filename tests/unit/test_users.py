import pytest
from unittest.mock import AsyncMock, MagicMock
from exceptions.authentication_exception import TokenTypeException, UserNotFoundException
from schemas.user import UserInfoSchema
from security import create_token
from services.user_service import UserService


@pytest.fixture
def mock_user_repository():
    return AsyncMock()

@pytest.fixture
def user_service(mock_user_repository):
    return UserService(user_repository=mock_user_repository)


@pytest.mark.asyncio
async def test_get_user_success(user_service, mock_user_repository):
    token = create_token(token_data = {'sub': '1'}, expires_time_minutes = 30, token_type = 'access')
    fake_user = MagicMock(
        id=1, 
        full_name='Ivan Ivanovich', 
        email='user228@gmail.com', 
        phone_number='+380501112233',
        avatar_url='https://fojohxjzxvieoakjyzwz.supabase.co/storage/v1/object/public/images/users/default_avatar.jpg',
    )
    mock_user_repository.get_user_by_id.return_value = fake_user
    result = await user_service.get_user(token)
    assert isinstance(result, UserInfoSchema)
    assert result.full_name == "Ivan Ivanovich"
    mock_user_repository.get_user_by_id.assert_awaited_once_with(1)
    
@pytest.mark.asyncio
async def test_get_user_wrong_token_type(user_service):
    token = create_token(token_data = {'sub': '1'}, expires_time_minutes = 30, token_type = 'refresh')
    with pytest.raises(TokenTypeException):
        await user_service.get_user(token)
    
@pytest.mark.asyncio
async def test_get_user_not_found(user_service, mock_user_repository):
    token = create_token(token_data = {'sub': '1'}, expires_time_minutes = 30, token_type = 'access')
    mock_user_repository.get_user_by_id.return_value = None
    with pytest.raises(UserNotFoundException):
        await user_service.get_user(token)
    

    