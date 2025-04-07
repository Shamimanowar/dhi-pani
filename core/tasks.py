import dramatiq
from django.conf import settings
from periodiq import cron
import logging

logger = logging.getLogger(__name__)


@dramatiq.actor(periodic=cron("0 0 * * *"))  # Runs once a day at midnight
def daily_task():
    logger.info("This task runs once a day at midnight.")
