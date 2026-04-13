import sys
import logging


class SGException(Exception):
    """Raise if anything is wrong"""

    def __init__(self, message, scope, *args, error=Exception):
        self.message = message
        self.scope = scope
        self.error = error
        super(SGException, self).__init__(message, scope, *args)


class FlushingStreamHandler(logging.StreamHandler):
    """
    StreamHandler that calls flush() after every emitted record.

    Python's default StreamHandler does NOT flush after each write when stdout
    is not a TTY (e.g. AWS Lambda / CloudWatch).  Without this, log lines sit
    in the OS buffer and are either dropped or only appear in CloudWatch once
    the process exits — making real-time debugging impossible.
    """

    def emit(self, record: logging.LogRecord) -> None:
        super().emit(record)
        self.flush()


# ---------------------------------------------------------------------------
# Root-logger configuration
# ---------------------------------------------------------------------------
# We configure the ROOT logger (not just a named child) so that every module
# that calls logging.getLogger(__name__) automatically inherits this handler.
#
# `force=True` is required in Python 3.8+ to replace any handler that may
# have been installed by an earlier basicConfig() call (e.g. from a Lambda
# runtime wrapper).
# ---------------------------------------------------------------------------
_formatter = logging.Formatter(
    fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%d-%b-%y %H:%M:%S",
)

_handler = FlushingStreamHandler(sys.stdout)
_handler.setFormatter(_formatter)

logging.basicConfig(
    handlers=[_handler],
    level=logging.INFO,
    force=True,   # override any existing root-logger config (Lambda runtime etc.)
)

logger = logging.getLogger(__name__)
logger.info("Logger setup completed (FlushingStreamHandler active — CloudWatch real-time logging enabled)")
