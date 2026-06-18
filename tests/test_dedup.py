import tempfile
import time
import unittest
from pathlib import Path

from chainlog_alert_router.dedup import DedupStore


class DedupTests(unittest.TestCase):
    def test_dedup_persists_seen_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            store = DedupStore(path, ttl_seconds=60)
            self.assertFalse(store.is_duplicate("abc"))
            store.mark("abc")
            store.save()

            loaded = DedupStore(path, ttl_seconds=60)
            self.assertTrue(loaded.is_duplicate("abc"))

    def test_dedup_prunes_expired_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            store = DedupStore(path, ttl_seconds=1)
            store.seen["old"] = time.time() - 10
            self.assertFalse(store.is_duplicate("old"))
            self.assertNotIn("old", store.seen)


if __name__ == "__main__":
    unittest.main()
