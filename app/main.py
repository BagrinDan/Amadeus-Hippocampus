import logging
import sys

from app.services.cli_service_impl import CliServiceImpl
from app.hippocampus import Hippocampus
from app.services.interfaces.cli_service import CliService

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # не мешать запросами в диалоге


def main() -> int:
    cli: CliService = CliServiceImpl(Hippocampus())
    return cli.run()


if __name__ == "__main__":
    sys.exit(main())
