# syntax=docker/dockerfile:1.7
ARG RUNTIME_TAG=latest

# ベースイメージ
FROM python:3.15-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# イメージ内の venv はビルド時に確定済みなので、`uv run` が起動のたびに再 sync
# するのを止める。コンテナ起動が速くなり、実行時に venv へ書き込まなくなる。
# (これが無いと `uv run` が pyproject.toml の default-groups を見て、下でわざわざ
#  除外した analyze グループをテスト実行時に入れ直してしまう)
ENV UV_NO_SYNC=1

WORKDIR /app

# uv をバージョン固定で取得
COPY --from=ghcr.io/astral-sh/uv:0.13.17 /uv /usr/local/bin/uv

# 1. 開発用ランタイムのビルド
FROM base AS dev_runtime

# analyze グループ(jupyter/matplotlib 系 80 パッケージ)は src/tests から一切
# 使っていないので、このイメージには入れない。ローカルで notebook を触るときは
# ホスト側で `uv sync --group analyze` する
ARG UV_GROUPS="--no-default-groups --group api --group auth --group worker --group dev"

# 依存の解決だけを先に済ませてレイヤを分ける。
# src/tests を触っただけでは 200 パッケージの再インストールが走らなくなる
COPY pyproject.toml .python-version uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project ${UV_GROUPS}

COPY src /app/src
COPY tests /app/tests
COPY alembic /app/alembic
COPY alembic.ini pytest.ini ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen ${UV_GROUPS}

## 2. 開発用ランタイムを使用して起動
FROM dev_runtime AS dev

CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--reload"]

## 3. （以前の test ステージは削除。CI のテストはイメージを使わず runner 上で uv run する）


# 4. 本番用ランタイムのビルド
FROM base AS prod_runtime

# `--no-dev` は dev グループしか外さないため、default-groups に入っている
# analyze(jupyter/matplotlib) が本番イメージにまで載っていた。必要な
# グループだけを明示する
ARG UV_GROUPS="--no-default-groups --group api --group auth"

COPY pyproject.toml .python-version uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project ${UV_GROUPS}

COPY src /app/src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen ${UV_GROUPS}

# 5. 本番用ランタイム
# 以前は kirimaru/fastapi-practice_prod-runtime:${RUNTIME_TAG} から作っていたが、その image を
# ビルドして push している所がどこにも無く、このステージはビルドできなかった。同じ Dockerfile の
# prod_runtime ステージから作る
FROM prod_runtime AS prod

# 非 root ユーザで実行する。/app は root 所有・読み取り専用のままにする。
# 以前は `chown -R app:app /app` で venv（約 200 パッケージ）を丸ごと書き換えており、
# 同じ中身のレイヤーがもう 1 枚できていた（6 秒 + キャッシュ書き出しが倍）。
# アプリは /app に書き込まない（UV_NO_SYNC=1 で uv run も venv を触らない、バイトコードはビルド時にコンパイル済み）
# （src は prod_runtime で COPY 済みなので、ここで再度 COPY しない）
RUN groupadd --system app && useradd --system --gid app --no-create-home --home /app app
USER app
# 実行時の `uv run` は $HOME/.cache/uv にキャッシュを作ろうとする。/app は書き込めないので切る
# （UV_NO_SYNC=1 なので実行時にパッケージは入れず、キャッシュは要らない）
ENV UV_NO_CACHE=1

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/docs', timeout=3).status==200 else 1)" || exit 1

CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]


# 6. Celery worker 用。API の依存（FastAPI など）は入れず、共通の依存と worker グループだけ
FROM base AS worker

ARG UV_GROUPS="--no-default-groups --group worker"

COPY pyproject.toml .python-version uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project ${UV_GROUPS}

COPY src /app/src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen ${UV_GROUPS}

# prod と同じく /app は root 所有のまま（chown -R で venv を複製しない）
RUN groupadd --system app && useradd --system --gid app --no-create-home --home /app app
USER app
# 実行時の `uv run` は $HOME/.cache/uv にキャッシュを作ろうとする。/app は書き込めないので切る
# （UV_NO_SYNC=1 なので実行時にパッケージは入れず、キャッシュは要らない）
ENV UV_NO_CACHE=1

# 並列数は既定で CPU コア数。WORKER_CONCURRENCY で変えられる
CMD ["sh", "-c", "exec uv run celery -A src.worker.celery_app worker --loglevel=INFO -O fair ${WORKER_CONCURRENCY:+--concurrency=$WORKER_CONCURRENCY}"]
