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


class BudgetTests(unittest.TestCase):
    @patch.dict(os.environ, IG_HANDLE='freeg_yan01', GITHUB_ACTIONS='true', GITHUB_EVENT_NAME='schedule')
    @patch('buffer_reels.query')
    def test_cached_target_still_checked(self,q):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,RUNNER_TEMP=tmp):
            c=dict(id='c',service='instagram',name='freeg_yan01',isDisconnected=False,isLocked=False)
            both=dict(posts=dict(edges=[]),pending=dict(edges=[]))
            q.side_effect=[dict(account=dict(organizations=[dict(id='o')])),dict(channels=[c]),both,
                           dict(both,channels=[c]),dict(both,channels=[dict(c,isLocked=True)])]
            self.assertEqual(b.account()[0],('o','c'))
            self.assertEqual(b.account()[0],('o','c'))
            self.assertEqual(q.call_count,4)
            with self.assertRaises(ValueError):
                b.account()

    @patch.dict(os.environ, AUTO_PUBLISH="yes", GITHUB_EVENT_NAME="schedule", BUFFER_API_KEY="test")
    @patch("buffer_reels.call")
    def test_schedule_receipt_in_mutation(self,call):
        due=b.datetime.now(b.timezone.utc)+b.timedelta(hours=2)
        path=Mock()
        path.name="reel.mp4"
        path.stat.return_value.st_size=4
        path.read_bytes.return_value=b"test"
        post=dict(id="p",channelId="c",status="scheduled",dueAt=due.isoformat())
        call.side_effect=[dict(type="video",status="ready",id="a"),dict(data=dict(createPost=dict(post=post)))]
        b.publish(("o","c"),path,"caption",target_time=due)
        self.assertEqual(call.call_count,2)
        self.assertIn(b"post{id channelId status dueAt}",call.call_args.args[2])
