import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.starlette import StarletteIntegration

from src.helper.config import settings


class Sentry:
    @classmethod
    def init_sentry(cls) -> None:
        if not settings.SENTRY_DSN or settings.ENV == "local":
            return

        # sentry-sdk 3 で enable_tracing / profiles_sample_rate / transaction_style が廃止された。
        # - トレースは traces_sample_rate を指定するだけで有効になる
        # - プロファイルは continuous profiling に一本化。lifecycle="trace" でトレース中だけ取る
        #   （2 系の profiles_sample_rate=1.0 = 全トランザクションを取る、に相当）
        # - トランザクション名はルートのパス（/users/{user_id}）に固定。関数名（endpoint）は選べない
        sentry_sdk.init(
            dsn=str(settings.SENTRY_DSN),
            traces_sample_rate=1.0,
            profile_session_sample_rate=1.0,
            profile_lifecycle="trace",
            integrations=[
                StarletteIntegration(),
                FastApiIntegration(),
            ],
        )
