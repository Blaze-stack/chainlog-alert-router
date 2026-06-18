import unittest

from chainlog_alert_router.models import Event
from chainlog_alert_router.rules import evaluate_rules, matches_rule


class RuleTests(unittest.TestCase):
    def test_kind_and_severity_threshold(self):
        event = Event(source="s", kind="chainlog", severity="error", message="boom")
        self.assertTrue(matches_rule(event, {"kind": "chainlog", "severity_at_least": "warning"}))
        self.assertFalse(matches_rule(event, {"kind": "status", "severity_at_least": "warning"}))

    def test_message_contains_is_case_insensitive(self):
        event = Event(source="s", kind="search", severity="warning", message="Deploy Failed hard")
        self.assertTrue(matches_rule(event, {"message_contains": "deploy failed"}))

    def test_monitor_down(self):
        event = Event(source="s", kind="status", severity="error", message="", status="down")
        self.assertTrue(matches_rule(event, {"monitor_down": True}))

    def test_failed_edgepower_job(self):
        event = Event(
            source="s",
            kind="edgepower.job",
            severity="error",
            message="job failed",
            job="edge-123",
            edgepower_status="failed",
        )
        self.assertTrue(matches_rule(event, {"failed_edgepower_job": True}))

    def test_evaluate_rules_returns_dedup_key(self):
        event = Event(source="s", kind="search.error", severity="error", message="bad index")
        alerts = evaluate_rules([event], [{"name": "search-errors", "match": {"equals": {"kind": "search.error"}}}])
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0].rule, "search-errors")
        self.assertEqual(len(alerts[0].dedup_key), 64)


if __name__ == "__main__":
    unittest.main()
