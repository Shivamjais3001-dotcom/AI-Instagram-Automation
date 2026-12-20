import base64
import json
import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import main
import news


class Tests(unittest.TestCase):
    def test_dates_and_duplicates(self):
        now = datetime(2026, 1, 3, tzinfo=timezone.utc)
        rss = "<rss>" + "".join(
            f"<item><title>A</title><description>B</description><link>https://example.org/a</link>"
            f"<pubDate>{date}</pubDate></item>" for date in (
                "2026-01-02T01:00:00Z", "2026-01-01T01:00:00Z", "bad",
                "2026-01-04T00:00:00Z", "Fri, 02 Jan 2026 15:00:00 GMT")) + "</rss>"
        rows = list(news.parse(rss, "test", now))
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(list(news.unique(rows))), 1)

    @patch("main.generate", return_value={"text": '{"index":-1,"lines":[]}'})
    def test_reject_invalid_index(self, mock):
        with self.assertRaises(ValueError):
            main.select([{}], "")

    @patch.dict(os.environ, IG_USER_ID="1", META_TOKEN="test")
    @patch("main.collect", return_value=[{"source":"Test","link":"https://example.org/a"}])
    @patch("main.time.sleep")
    @patch("main.call")
    @patch("main.generate")
    def test_mock_publish(self, generate, call, sleep, collect):
        voice = {"inlineData":{"mimeType":"audio/L16;rate=24000",
                               "data":base64.b64encode(bytes(96000))}}
        generate.side_effect = [{"text":json.dumps({"index":0,"lines":main.DEMO})}]+[voice]*4
        call.side_effect = [{"data":[]},{"id":"2","uri":"https://rupload.facebook.com/test"},
                            {"success":True},{"status_code":"IN_PROGRESS"},
                            {"status_code":"FINISHED"},{"id":"3"}]
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp, patch.object(main,"OUT",Path(tmp)):
            main.main("publish")
            self.assertGreater((Path(tmp)/"reel.mp4").stat().st_size, 1000)
        self.assertTrue(call.call_args.args[0].endswith("/media_publish"))

    @patch.dict(os.environ, IG_USER_ID="1")
    @patch("main.collect", return_value=[{"link":"https://example.org/a"}])
    @patch("main.graph", return_value={"data":[{"caption":"https://example.org/a"}]})
    @patch("main.generate")
    def test_skip_repeat(self, generate, graph, collect):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp, patch.object(main,"OUT",Path(tmp)):
            main.main("publish")
        generate.assert_not_called()
