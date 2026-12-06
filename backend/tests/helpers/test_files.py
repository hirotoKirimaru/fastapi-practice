import tempfile
from collections.abc import AsyncGenerator
from io import StringIO

import polars


class TestFiles:
    @classmethod
    async def create_file(cls, csv_data: str) -> AsyncGenerator:
        datafile = StringIO(csv_data)
        # pandas の書き方（skipinitialspace / dtype=str / to_csv）のままだったので polars の API にする。
        # infer_schema=False で全列を文字列として読む（dtype=str 相当）
        df = polars.read_csv(datafile, infer_schema=False)
        with tempfile.NamedTemporaryFile() as tmp:
            df.write_csv(tmp.name)
            with open(tmp.name, "rb") as file:
                yield file
