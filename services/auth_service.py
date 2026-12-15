from datetime import datetime
from exceptions.access_denied_exception import EmailNotVerifiedException
from exceptions.authentication_exception import PasswordNotVerifiedException, TokenTypeException, UserNotFoundException
from exceptions.email_already_used_exception import EmailAlreadyUsedException
from repositories.user_repository import UserRepository
from schemas.token import TokenSchema
from schemas.user import UserRegisterSchema, UserLoginSchema
from security import get_password_hash, verify_password, create_token, decode_refresh_token

class AuthService:
    def __init__(self, user_repository: UserRepository):
        self.__user_repository = user_repository
        
    async def register_user(self, user_register: UserRegisterSchema):
        existing_user = await self.__user_repository.get_user_by_email(user_register.email)
        if existing_user is not None:
            if existing_user.is_verified:
                raise EmailAlreadyUsedException()
            new_password = get_password_hash(user_register.password)
            await self.__user_repository.update_user({
                "id": existing_user.id,
                "phone_number": user_register.phone_number,
                "full_name": user_register.full_name,
                "password": new_password,
                "created_at": datetime.now(),
            })
            return
        user_register.password = get_password_hash(user_register.password)
        await self.__user_repository.create_user(user_register)
        
    async def login_user(self, user_login: UserLoginSchema):
        db_user = await self.__user_repository.get_user_by_email(user_login.email)
        if db_user is None:
            raise UserNotFoundException()
        is_password_verified = verify_password(user_login.password, db_user.password)
        if not is_password_verified:
            raise PasswordNotVerifiedException()
        if not db_user.is_verified:
            raise EmailNotVerifiedException()
        access_token = create_token(token_data = {'sub': str(db_user.id)}, expires_time_minutes = 30, token_type = 'access')
        refresh_token = create_token(token_data = {'sub': str(db_user.id)}, expires_time_minutes = 43200, token_type = 'refresh')
        return TokenSchema(access_token = access_token, refresh_token = refresh_token)
        
    async def refresh_token(self, token: str):
        payload = decode_refresh_token(token)
        token_type = payload.get('type')
        if token_type != 'refresh':
            raise TokenTypeException()
        user_id = int(payload.get('sub'))
        db_user = await self.__user_repository.get_user_by_id(user_id)
        if db_user is None:
            raise UserNotFoundException()
        access_token = create_token(token_data = {'sub': str(user_id)}, expires_time_minutes = 30, token_type = 'access')
        return TokenSchema(access_token = access_token)
        