import unittest
from inspect_ops import evaluate, make_report


class InspectionTests(unittest.TestCase):
    def test_healthy_service(self):
        services = [{"name": "login", "state": "running", "latency_ms": 100, "disk_percent": 40}]
        self.assertEqual(evaluate(services, [])[0]["status"], "正常")

    def test_multiple_issues(self):
        services = [{"name": "world", "state": "stopped", "latency_ms": 400, "disk_percent": 90}]
        events = [{"service": "world", "level": "ERROR", "message": "超时"}] * 3
        result = evaluate(services, events)[0]
        self.assertEqual(len(result["issues"]), 4)
        self.assertEqual(result["error_count"], 3)
        self.assertIn("超时", make_report([result], events))

    def test_threshold_boundary(self):
        services = [{"name": "login", "state": "running", "latency_ms": 300, "disk_percent": 84}]
        self.assertEqual(evaluate(services, [])[0]["status"], "正常")


if __name__ == "__main__":
    unittest.main()
