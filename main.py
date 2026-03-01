#!/usr/bin/env python3
"""
Local AI Assistant — Autonomous Telegram bot powered by llama.cpp.
Runs entirely on-device, no cloud APIs required.
"""

import sys
import signal
from utils import setup_logging, logger
from database import init_db
from bot import run_bot


def main():
    setup_logging()
    logger.info("=" * 50)
    logger.info("Local AI Assistant starting up")
    logger.info("=" * 50)

    # Graceful shutdown
    def handle_signal(signum, frame):
        logger.info("Received signal %d, shutting down...", signum)
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Initialize database
    init_db()

    # Run bot (blocking)
    run_bot()


if __name__ == "__main__":
    main()
