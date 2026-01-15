import os
from enum import Enum


class LoggingFormat(Enum):
    DEV = "dev"
    JSON = "json"
    LOGFMT = "logfmt"


LOGGING_FORMAT = LoggingFormat(os.environ.get("LOGGING_FORMAT", LoggingFormat.DEV.value))
