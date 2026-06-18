import unittest

from chainlog_alert_router.sources import parse_source_payload


class SourceParsingTests(unittest.TestCase):
    def test_parse_chainlog_events_array(self):
        events = parse_source_payload(
            {"name": "chainlog", "type": "chainlog"},
            {"events": [{"kind": "deploy", "severity": "error", "message": "deploy failed"}]},
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].kind, "deploy")
        self.assertEqual(events[0].severity, "error")

    def test_parse_status_monitor(self):
        events = parse_source_payload(
            {"name": "status", "type": "status"},
            {"monitors": [{"name": "api", "status": "down", "message": "api unavailable"}]},
        )
        self.assertEqual(events[0].monitor, "api")
        self.assertEqual(events[0].status, "down")
        self.assertEqual(events[0].severity, "error")

    def test_parse_edgepower_job(self):
        events = parse_source_payload(
            {"name": "edgepower", "type": "edgepower"},
            {"jobs": [{"kind": "edgepower.job", "job_id": "42", "job_status": "failed"}]},
        )
        self.assertEqual(events[0].job, "42")
        self.assertEqual(events[0].edgepower_status, "failed")


if __name__ == "__main__":
    unittest.main()
