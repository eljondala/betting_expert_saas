import unittest
from unittest.mock import MagicMock, PropertyMock, patch

from app.services.task_scheduler import ensure_scheduler_started, scheduler


class TaskSchedulerTests(unittest.TestCase):
    def test_ensure_scheduler_started_does_not_refresh_sports_synchronously(self) -> None:
        app = MagicMock()
        app.config.get.return_value = True
        app.app_context.return_value.__enter__.return_value = None
        app.app_context.return_value.__exit__.return_value = None

        with patch("app.services.task_scheduler.seed_reference_data") as seed_reference_data, \
             patch("app.services.task_scheduler.refresh_all_sports") as refresh_all_sports, \
             patch.object(type(scheduler), "running", new_callable=PropertyMock, return_value=False), \
             patch("app.services.task_scheduler.scheduler.add_job") as add_job, \
             patch("app.services.task_scheduler.scheduler.start") as scheduler_start:
            ensure_scheduler_started(app)

        seed_reference_data.assert_called_once()
        refresh_all_sports.assert_not_called()
        self.assertEqual(add_job.call_count, 2)
        refresh_job_call = add_job.call_args_list[0]
        self.assertEqual(refresh_job_call.kwargs["id"], "refresh-all-sports")
        self.assertIn("next_run_time", refresh_job_call.kwargs)
        scheduler_start.assert_called_once()


if __name__ == "__main__":
    unittest.main()
