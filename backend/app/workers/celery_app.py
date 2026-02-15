"""
Celery application configuration for async task processing.
Replaces the interval polling loop from Electron version.
"""

from celery import Celery
from celery.signals import task_prerun, task_postrun, task_failure
from loguru import logger

from app.core.config import settings


# Create Celery app
celery_app = Celery(
    "vision_avatar",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

# Configure Celery
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    
    # Timezone
    timezone="UTC",
    enable_utc=True,
    
    # Task execution
    task_acks_late=True,  # Acknowledge after task completes
    task_reject_on_worker_lost=True,  # Reject if worker dies
    task_track_started=True,  # Track when task starts
    
    # Result backend
    result_expires=3600,  # Results expire after 1 hour
    result_extended=True,  # Store additional metadata
    
    # Worker
    worker_prefetch_multiplier=1,  # One task at a time (for GPU tasks)
    worker_max_tasks_per_child=50,  # Restart worker after 50 tasks (prevent memory leaks)
    
    # Retry
    task_default_retry_delay=30,  # 30 seconds between retries
    task_max_retries=3,  # Max 3 retries
    
    # Timeouts
    task_soft_time_limit=1800,  # 30 minutes soft limit
    task_time_limit=2400,  # 40 minutes hard limit
    
    # Logging
    worker_log_format="[%(asctime)s: %(levelname)s/%(processName)s] %(message)s",
    worker_task_log_format="[%(asctime)s: %(levelname)s/%(processName)s][%(task_name)s(%(task_id)s)] %(message)s",
)

# Auto-discover tasks from these modules
celery_app.autodiscover_tasks(["app.workers"])
# Ensure all task modules are registered
import app.workers.video_tasks  # noqa
import app.workers.video_tasks_orchestrated  # noqa
import app.workers.reaper_tasks  # noqa

# Periodic Tasks (Beat)
celery_app.conf.beat_schedule = {
    "reap-idle-workers-every-60s": {
        "task": "app.workers.reaper_tasks.reap_idle_workers",
        "schedule": 60.0,
    },
}


# Signal handlers for logging
@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, **extra):
    """Log when task starts."""
    logger.info(f"Task starting: {task.name}[{task_id}] args={args} kwargs={kwargs}")


@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, args=None, kwargs=None, retval=None, state=None, **extra):
    """Log when task completes."""
    logger.info(f"Task completed: {task.name}[{task_id}] state={state}")


@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, args=None, kwargs=None, traceback=None, einfo=None, **extra):
    """Log when task fails."""
    logger.error(f"Task failed: {sender.name}[{task_id}] exception={exception}")
    logger.error(f"Traceback: {traceback}")


# Health check task
@celery_app.task(name="app.workers.celery_app.health_check")
def health_check():
    """Simple health check task to verify Celery is working."""
    logger.info("Health check task executed")
    return {"status": "healthy", "message": "Celery is working"}


if __name__ == "__main__":
    celery_app.start()
