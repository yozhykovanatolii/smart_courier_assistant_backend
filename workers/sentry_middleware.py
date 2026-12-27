from typing import Any
import sentry_sdk
from taskiq import TaskiqMessage, TaskiqMiddleware, TaskiqResult

class SentryMiddleware(TaskiqMiddleware):
    async def on_error(
        self,
        message: TaskiqMessage,
        result: TaskiqResult[Any],
        exception: BaseException,
    ) -> None:
        with sentry_sdk.push_scope() as scope:
            scope.set_tag("taskiq.task_name", message.task_name)
            scope.set_tag("taskiq.task_id", message.task_id)
            sentry_sdk.capture_exception(exception)