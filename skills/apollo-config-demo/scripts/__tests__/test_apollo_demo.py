import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import apollo_demo  # noqa: E402


class TestApolloDemo(unittest.TestCase):
    def test_redacts_sensitive_keys_by_default(self) -> None:
        sample = [
            {
                "baseInfo": {"namespaceName": "application"},
                "items": [
                    {"item": {"key": "timeout.ms", "value": "3000"}},
                    {"item": {"key": "db.password", "value": "SuperSecretPass!"}},
                    {"item": {"key": "stripe.api_key", "value": "demo_key_12345"}},
                ],
            }
        ]
        redacted = apollo_demo.redact_apollo_namespaces(sample, show_secrets=False)
        items = redacted[0]["items"]
        self.assertEqual(items[0]["item"]["value"], "3000")
        self.assertTrue(items[1]["item"]["value"].startswith("<redacted:len=16:sha="))
        self.assertNotIn("SuperSecretPass!", items[1]["item"]["value"])
        self.assertTrue(items[2]["item"]["value"].startswith("<redacted:"))

        unmasked = apollo_demo.redact_apollo_namespaces(sample, show_secrets=True)
        self.assertEqual(unmasked[0]["items"][1]["item"]["value"], "SuperSecretPass!")

    def test_apps_command_calls_local_apollo_channel(self) -> None:
        buf = io.StringIO()
        with (
            patch.object(
                apollo_demo,
                "call_apollo_channel",
                return_value=(200, {"success": True, "data": {"status": 200, "body": [{"appId": "order-service"}]}}),
            ) as mocked,
            redirect_stdout(buf),
        ):
            rc = apollo_demo.main(["apps"])
            self.assertEqual(rc, 0)
            mocked.assert_called_once_with("/apps")
            self.assertEqual(json.loads(buf.getvalue()), [{"appId": "order-service"}])

    def test_returns_nonzero_on_pending_confirm(self) -> None:
        with patch.object(
            apollo_demo,
            "call_apollo_channel",
            return_value=(403, {"success": False, "error": {"code": "CHANNEL_PENDING_CONFIRM", "message": "pending"}}),
        ):
            rc = apollo_demo.main(["whoami"])
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
