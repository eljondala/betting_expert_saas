from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler


scheduler = BackgroundScheduler(timezone="UTC")


def init_extensions(app) -> None:
    return None
