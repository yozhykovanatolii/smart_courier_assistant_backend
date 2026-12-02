from unittest.mock import AsyncMock, MagicMock
import pytest
from exceptions.email_already_used_exception import EmailAlreadyUsedException
from schemas.user import UserRegisterSchema
from security import get_password_hash
from services.auth_service import AuthService

@pytest.fixture
def mock_user_repository():
    return AsyncMock()

@pytest.fixture
def auth_service(mock_user_repository):
    return AuthService(user_repository=mock_user_repository)


@pytest.mark.asyncio
async def test_register_user_success(auth_service, mock_user_repository):
    mock_user_repository.get_user_by_email.return_value = None
    raw_password = "56passwordA#"
    register_data = UserRegisterSchema(
        full_name='Ivan Ivanovich', 
        email='user228@gmail.com', 
        password=raw_password,
        phone_number='+380501112233',
    )
    await auth_service.register_user(register_data)
    assert register_data.password != raw_password
    mock_user_repository.create_user.assert_awaited_once_with(register_data)
   
@pytest.mark.asyncio 
async def test_register_user_is_verified(auth_service, mock_user_repository):
    raw_password = "56passwordA#"
    fake_user = MagicMock(
        id=1, password=get_password_hash(raw_password), is_verified=True
    )
    mock_user_repository.get_user_by_email.return_value = fake_user
    register_data = UserRegisterSchema(
        full_name='Ivan Ivanovich', 
        email='user228@gmail.com', 
        password=raw_password,
        phone_number='+380501112233',
    )
    with pytest.raises(EmailAlreadyUsedException):
        await auth_service.register_user(register_data)
        
@pytest.mark.asyncio
async def test_register_user_unverified_updates_existing_user(
    auth_service, mock_user_repository
):
    fake_user = MagicMock(id=7, is_verified=False)
    mock_user_repository.get_user_by_email.return_value = fake_user
    raw_password = '56passwordA#'
    register_data = UserRegisterSchema(
        full_name="Petro Petrovich",
        email="user228@gmail.com",
        password=raw_password,
        phone_number="+380509998877",
    )
    await auth_service.register_user(register_data)
    mock_user_repository.update_user.assert_awaited_once()
    mock_user_repository.create_user.assert_not_awaited()
    updated_dict = mock_user_repository.update_user.call_args[0][0]
    assert updated_dict["id"] == 7
    assert updated_dict["full_name"] == "Petro Petrovich"
    assert updated_dict["phone_number"] == "+380509998877"
    assert updated_dict["password"] != raw_password
    