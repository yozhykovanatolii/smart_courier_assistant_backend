import sentry_sdk
from contextlib import asynccontextmanager
from fastapi import FastAPI
from api.router import api_router
from database.postgresql import init_postgresql_db
from database.redis import close_redis
from exceptions.error_handlers import register_error_handlers
from taskiq_app import broker
from config import settings


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_postgresql_db()
    await broker.startup()
    yield
    await broker.shutdown()
    await close_redis()


sentry_sdk.init(
    dsn=settings.sentry_dsn,
    traces_sample_rate=1.0,
    profiles_sample_rate=0.2,
    send_default_pii=True,
)
app = FastAPI(lifespan=lifespan)
app.include_router(api_router)
register_error_handlers(app)