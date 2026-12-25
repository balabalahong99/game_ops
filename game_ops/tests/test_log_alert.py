import unittest
from unittest.mock import patch, MagicMock
from log_alert import analyze, message, payload_for, send_alert


class AlertTests(unittest.TestCase):
    def test_nginx_counts_and_paths(self):
        lines = [
            '127.0.0.1 - - [time] "GET /api/login?x=1 HTTP/1.1" 500 1',
            '127.0.0.1 - - [time] "GET /api/login HTTP/1.1" 502 1',
            '127.0.0.1 - - [time] "GET /health HTTP/1.1" 200 1',
            'bad line',
        ]
        counts, paths, skipped = analyze(lines, "nginx")
        self.assertEqual(counts["5xx"], 2)
        self.assertEqual(paths["/api/login"], 2)
        self.assertEqual(skipped, 1)

    def test_app(self):
        counts, paths, skipped = analyze([
            "time ERROR path=/login failure",
            "time INFO path=/health fine"
        ], "app")
        self.assertEqual(counts["ERROR"], 1)
        self.assertEqual(paths["/login"], 1)
        self.assertEqual(skipped, 0)

    def test_payloads(self):
        self.assertEqual(payload_for("feishu", "hi")["content"]["text"], "hi")
        for provider in ("wecom", "dingtalk"):
            self.assertEqual(payload_for(provider, "hi")["text"]["content"], "hi")

    @patch("log_alert.urlopen")
    def test_send_mock(self, opener):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"errcode":0}'
        opener.return_value = response
        send_alert("wecom", "test", "https://example.com/hook")
        self.assertEqual(opener.call_count, 1)

    @patch("log_alert.urlopen")
    def test_rejected_response(self, opener):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"code":123}'
        opener.return_value = response
        with self.assertRaises(RuntimeError):
            send_alert("feishu", "test", "https://example.com/hook")


if __name__ == "__main__":
    unittest.main()
