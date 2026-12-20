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
    @patch("studio.photo_for", return_value=None)
    @patch("main.collect", return_value=[{"title":"New tool","source":"Test","link":"https://example.org/a"}])
    @patch("main.time.sleep")
    @patch("main.call")
    @patch("main.generate")
    def test_mock_publish(self, generate, call, sleep, collect, photo):
        voice = {"inlineData":{"mimeType":"audio/L16;rate=24000",
                               "data":base64.b64encode(bytes(24*48000))}}
        generate.side_effect = [{"text":json.dumps({"index":0,"lines":["Test this example with your own data and compare the result against the original document for accuracy."]*4,"title":"Test","panels":[["One","Two"]]*4})}]+[voice]
        call.side_effect = [{"data":[]},{"id":"2","uri":"https://rupload.facebook.com/test"},
                            {"success":True},{"status_code":"IN_PROGRESS"},
                            {"status_code":"FINISHED"},{"id":"3"}]
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp, patch.object(main,"OUT",Path(tmp)):
            main.main("publish")
            self.assertEqual(generate.call_count,2)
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

    def test_reject_short_clip(self):
        import tempfile
        import wave
        from pathlib import Path
        from motion import produce
        with tempfile.TemporaryDirectory() as tmp:
            with wave.open(str(Path(tmp)/"speech.wav"),"wb") as f:
                f.setparams((1,2,24000,0,"NONE","NONE"))
                f.writeframes(bytes(20*48000))
            with self.assertRaises(ValueError):
                produce({},Path(tmp))

    def test_independent_topics(self):
        from lessons import LESSONS
        self.assertEqual(len({x["slug"] for x in LESSONS}),4)
        for item in LESSONS:
            self.assertEqual(len(item["panels"]),4)
            self.assertGreater(len(" ".join(item["script"]).split()),68)

    @patch.dict(os.environ, IG_USER_ID="7")
    @patch("post_one.publish")
    @patch("post_one.graph")
    @patch("post_one.subprocess.check_output",return_value=b"28.5")
    def test_publish_one_then_skip(self, probe, graph, publish):
        from post_one import post_one
        from lessons import LESSONS
        from pathlib import Path
        import tempfile
        item=LESSONS[2]
        slug=item["slug"]
        caption=" ".join(item["script"])+" "+item["url"]
        graph.side_effect=[{"data":[]},{"data":[{"caption":caption}]}]
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/slug
            folder.mkdir()
            (folder/"caption.txt").write_text(caption)
            post_one(slug,root)
            post_one(slug,root)
            publish.assert_called_once_with("7",folder/"reel.mp4",caption)
