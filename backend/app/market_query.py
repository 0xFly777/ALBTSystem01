from typing import Annotated, Literal

from fastapi import Query

InstrumentQuery = Annotated[str, Query(min_length=1, max_length=96, pattern=r"^[a-zA-Z0-9_:@.+/-]+$")]
Interval = Literal["1m", "5m", "15m", "1h", "4h", "1d"]
