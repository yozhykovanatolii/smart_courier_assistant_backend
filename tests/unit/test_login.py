import pytest
from unittest.mock import AsyncMock, MagicMock
from exceptions.access_denied_exception import EmailNotVerifiedException
from exceptions.authentication_exception import PasswordNotVerifiedException, UserNotFoundException
from schemas.token import TokenSchema
from schemas.user import UserLoginSchema
from security import get_password_hash
from services.auth_service import AuthService


@pytest.fixture
def mock_user_repository():
    return AsyncMock()

@pytest.fixture
def auth_service(mock_user_repository):
    return AuthService(user_repository=mock_user_repository)


@pytest.mark.asyncio
async def test_login_user_success(auth_service, mock_user_repository):
    raw_password = "56passwordA#"
    fake_user = MagicMock(
        id=1, password=get_password_hash(raw_password), is_verified=True
    )
    mock_user_repository.get_user_by_email.return_value = fake_user
    login_data = UserLoginSchema(email='user228@gmail.com', password='56passwordA#')
    result = await auth_service.login_user(login_data)
    assert isinstance(result, TokenSchema)
    assert isinstance(result.access_token, str)
    assert isinstance(result.refresh_token, str)
    mock_user_repository.get_user_by_email.assert_awaited_once_with(
        "user228@gmail.com"
    )
    
@pytest.mark.asyncio
async def test_login_user_not_found(auth_service, mock_user_repository):
    mock_user_repository.get_user_by_email.return_value = None
    login_data = UserLoginSchema(email='user228@gmail.com', password='56passwordA#')
    with pytest.raises(UserNotFoundException):
        await auth_service.login_user(login_data)
        
@pytest.mark.asyncio
async def test_login_user_email_not_verified(auth_service, mock_user_repository):
    raw_password = "56passwordA#"
    fake_user = MagicMock(
        id=1, password=get_password_hash(raw_password), is_verified=False,
    )
    mock_user_repository.get_user_by_email.return_value = fake_user
    login_data = UserLoginSchema(email='user228@gmail.com', password='56passwordA#')
    with pytest.raises(EmailNotVerifiedException):
        await auth_service.login_user(login_data)
        
@pytest.mark.asyncio
async def test_login_user_wrong_password(auth_service, mock_user_repository):
    raw_password = "57passwordA#"
    fake_user = MagicMock(
        id=1, password=get_password_hash(raw_password), is_verified=True,
    )
    mock_user_repository.get_user_by_email.return_value = fake_user
    login_data = UserLoginSchema(email='user228@gmail.com', password='56passwordA#')
    with pytest.raises(PasswordNotVerifiedException):
        await auth_service.login_user(login_data)
    