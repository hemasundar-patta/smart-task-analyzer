from django.test import TestCase

# Create your tests here.
from django.test import TestCase
from datetime import date, timedelta
from .scoring import score_tasks

class ScoringTests(TestCase):
    def test_overdue_task_gets_high_score(self):
        tasks = [
            {
                "external_id": "T1",
                "title": "Old bug",
                "due_date": (date.today() - timedelta(days=3)).isoformat(),
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": [],
            },
            {
                "external_id": "T2",
                "title": "Future task",
                "due_date": (date.today() + timedelta(days=10)).isoformat(),
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": [],
            },
        ]
        result = score_tasks(tasks)
        self.assertEqual(result["tasks"][0]["external_id"], "T1")

    def test_quick_win_preferred_in_fastest_strategy(self):
        today = date.today().isoformat()
        tasks = [
            {
                "external_id": "T1",
                "title": "Long task",
                "due_date": today,
                "estimated_hours": 5,
                "importance": 7,
                "dependencies": [],
            },
            {
                "external_id": "T2",
                "title": "Quick fix",
                "due_date": today,
                "estimated_hours": 1,
                "importance": 7,
                "dependencies": [],
            },
        ]
        result = score_tasks(tasks, strategy="fastest_wins")
        self.assertEqual(result["tasks"][0]["external_id"], "T2")

    def test_dependency_boost_for_blocking_task(self):
        today = date.today().isoformat()
        tasks = [
            {
                "external_id": "T1",
                "title": "Core API",
                "due_date": today,
                "estimated_hours": 3,
                "importance": 7,
                "dependencies": [],
            },
            {
                "external_id": "T2",
                "title": "Frontend feature",
                "due_date": today,
                "estimated_hours": 3,
                "importance": 7,
                "dependencies": ["T1"],
            },
        ]
        result = score_tasks(tasks, strategy="smart_balance")
        # T1 should be ahead because it unblocks T2
        self.assertEqual(result["tasks"][0]["external_id"], "T1")
