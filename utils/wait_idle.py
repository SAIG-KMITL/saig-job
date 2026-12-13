"""Wait until no saig-job job is running. A daemon restart fails running jobs.

Usage: python utils/wait_idle.py CONFIG_FILE [--poll SECONDS]
"""

import argparse
import time
from pathlib import Path

from saig_job.core.config import load_config
from saig_job.core.log import get_logger
from saig_job.daemon.server import DB_NAME
from saig_job.jobs.store import Store
from saig_job.scheduling.scheduler import RUNNING

# ============================
# Config
# ============================
DEFAULT_POLL_S = 60.0
LOG = get_logger("wait-idle")


# ============================
# Helpers
# ============================
def running_count(db: Path) -> int:
    if not db.exists():
        return 0
    return len(Store(db).list_jobs(None, (RUNNING,)))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wait until no job is running.")
    parser.add_argument("config", type=Path)
    parser.add_argument("--poll", type=float, default=DEFAULT_POLL_S, help="seconds between checks")
    return parser.parse_args()


# ============================
# Entry point
# ============================
def main() -> None:
    args = parse_args()
    db = load_config(args.config).state_dir / DB_NAME
    start = time.monotonic()
    while (count := running_count(db)) > 0:
        LOG.info("%d job(s) running, checking again in %gs", count, args.poll)
        time.sleep(args.poll)
    LOG.info("no job running, waited %.0fs", time.monotonic() - start)


if __name__ == "__main__":
    main()
