import httpx
import pytest_asyncio
from config import settings
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from database.postgresql import get_postgresql_db
from main import app

@pytest_asyncio.fixture(scope='session', autouse=True) 
async def setup_test_db():
    import models
    test_engine = create_async_engine(settings.test_postgres_url)
    async with test_engine.begin() as connection:
        await connection.run_sync(models.Base.metadata.drop_all)
        await connection.run_sync(models.Base.metadata.create_all)
    yield test_engine
    async with test_engine.begin() as connection:
        await connection.run_sync(models.Base.metadata.drop_all)
    await test_engine.dispose()
 
@pytest_asyncio.fixture()   
async def db_session(setup_test_db):
    connection = await setup_test_db.connect()
    transaction = await connection.begin()
    async_session_maker = async_sessionmaker(bind=connection, class_=AsyncSession, expire_on_commit=False)
    session = async_session_maker()
    yield session
    await session.close()
    await transaction.rollback()
    await connection.close()
    
@pytest_asyncio.fixture()
async def async_client(db_session):
    async def override_get_postgresql_db():
        yield db_session
    app.dependency_overrides[get_postgresql_db] = override_get_postgresql_db
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        yield client 
    app.dependency_overrides.clear()
    
      
    