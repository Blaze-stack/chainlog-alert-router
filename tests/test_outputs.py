import io
import json
import unittest
from unittest.mock import patch

from chainlog_alert_router.models import Alert, Event
from chainlog_alert_router.outputs import ChainlogOutput, ConsoleOutput, DiscordWebhookOutput


class OutputTests(unittest.TestCase):
    def test_console_writes_json_lines(self):
        stream = io.StringIO()
        alert = Alert("rule", Event("src", "kind", "error", "boom"), "key")
        ConsoleOutput(stream).send([alert])
        payload = json.loads(stream.getvalue())
        self.assertEqual(payload["rule"], "rule")
        self.assertEqual(payload["event"]["message"], "boom")

    @patch("chainlog_alert_router.outputs._post_json")
    def test_discord_payload_avoids_mass_mentions(self, post_json):
        alert = Alert("rule", Event("src", "kind", "error", "@everyone boom"), "key")
        DiscordWebhookOutput("https://discord.com/api/webhooks/x/y").send([alert])
        _, body = post_json.call_args.args
        self.assertEqual(body["allowed_mentions"], {"parse": []})

    @patch("chainlog_alert_router.outputs._post_json")
    def test_chainlog_sends_alerts_route_event(self, post_json):
        alert = Alert("rule", Event("src", "kind", "error", "boom"), "key")
        ChainlogOutput("https://chainlog.example.com/events", token="secret").send([alert])
        _, body = post_json.call_args.args
        self.assertEqual(body["kind"], "alerts.route")
        self.assertEqual(body["dedup_key"], "key")


if __name__ == "__main__":
    unittest.main()
