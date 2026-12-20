import os
import unittest
from unittest.mock import patch, Mock
import buffer_reels as b


@patch.dict(os.environ, BUFFER_API_KEY="test", IG_HANDLE="example")
class BufferTests(unittest.TestCase):
    @patch("buffer_reels.query")
    def test_wrong_channel(self, q):
        q.side_effect = [{"account":{"organizations":[{"id":"o"}]}},
                         {"channels":[{"service":"instagram","name":"other"}]}]
        with self.assertRaises(ValueError):
            b.account()

    @patch("buffer_reels.call")
    def test_disabled(self, call):
        with patch.dict(os.environ, AUTO_PUBLISH="no"), self.assertRaises(ValueError):
            b.publish(("o","c"),None,"test")
        call.assert_not_called()

    @patch("buffer_reels.call")
    @patch.dict(os.environ, AUTO_PUBLISH="yes", GITHUB_EVENT_NAME="schedule")
    def test_upload(self, call):
        path = Mock()
        path.name = "reel.mp4"
        path.stat.return_value.st_size = 4
        path.read_bytes.return_value = b"test"
        call.side_effect = [{"type":"video","status":"ready","id":"asset"},
                            {"data":{"createPost":{"post":{"id":"post"}}}}]
        with patch.object(b, "verify_delivery") as verify:
            b.publish(("o","c"),path,'test "caption"')
            verify.assert_called_once_with("post","c")
        self.assertEqual(call.call_args_list[0].args[2], b"test")
        self.assertIn(b"type:reel", call.call_args.args[2])

    def test_metrics(self):
        import daily
        now = daily.datetime.now(daily.IST)
        sample = dict(caption="#AIBrief", media_product_type="REELS",
                      timestamp=(now-daily.timedelta(days=2)).isoformat(),
                      metrics=[dict(type=k,value=v) for k,v in
                               [("reach",500),("saves",4),("shares",6)]])
        self.assertEqual(daily.audience([sample]*3,now),{"AI":20.0})

    @patch("buffer_reels.time.sleep")
    @patch("buffer_reels.query")
    def test_delivery(self, query, sleep):
        post=dict(id="p", channelId="c", status="sent", sentAt="2026-12-21T04:00:00Z",
                  externalLink="https://www.instagram.com/reel/ABC-123/?tracking=ignore")
        query.side_effect=[{"post":dict(post,status="scheduled")},{"post":post}]
        self.assertEqual(b.verify_delivery("p","c"),"https://www.instagram.com/reel/ABC-123/")
        self.assertEqual(query.call_count,2)

    @patch("buffer_reels.time.sleep")
    @patch("buffer_reels.query")
    def test_no_false_confirmations(self, query, sleep):
        post=dict(id="p",channelId="c",status="sent",sentAt="now",
                  externalLink="https://www.instagram.com/reel/ABC/")
        for update in [dict(channelId="other"),dict(status="failed"),dict(status="scheduled"),
                       dict(externalLink="https://example.com/reel/ABC/"),dict(sentAt=None)]:
            query.return_value={"post":dict(post,**update)}
            with self.assertRaises(RuntimeError):
                b.verify_delivery("p","c")
