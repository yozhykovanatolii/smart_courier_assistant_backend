import sentry_sdk
from config import settings

def init_sentry():
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        traces_sample_rate=1.0,
        profiles_sample_rate=0.2,
        send_default_pii=True,
    )