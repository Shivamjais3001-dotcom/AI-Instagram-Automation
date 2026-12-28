from datetime import datetime, timedelta
from unittest import TestCase
from unittest.mock import patch
import os
import daily
import buffer_reels as b
import recovery


def at(h,m=0,d=21):
    return datetime(2026,12,d,h,m,tzinfo=daily.IST)


def reel(slot,due,sent=False):
    return dict(timestamp=due.isoformat(),caption="#Brief"+slot.title(),
                media_product_type="REELS",sent=sent)


@patch.dict(os.environ,GITHUB_EVENT_NAME="schedule",ROLLING_QUEUE="yes",BUFFER_API_KEY="test")
class QueueTests(TestCase):
    def test_seven_hour_delay(self):
        now=at(16,30)
        self.assertEqual(daily.next_open([],now),("afternoon",at(14,7)))
        self.assertEqual(daily.next_open([reel("afternoon",at(14,27),True)],now),
                         ("dusk",at(17,7)))

    def test_evening_to_next_day(self):
        now=at(21)
        self.assertEqual(daily.next_open([],now),("evening",at(20,7)))
        rows=[reel("evening",at(21,15))]
        self.assertEqual(daily.next_open(rows,now),("morning",at(9,7,22)))
        rows.append(reel("morning",at(9,7,22)))
        self.assertEqual(daily.next_open(rows,now),("noon",at(11,7,22)))
        rows.append(reel("noon",at(11,7,22)))
        self.assertEqual(daily.next_open(rows,at(0,30,22)),("afternoon",at(14,7,22)))

    def test_no_late_morning_or_night_post(self):
        self.assertEqual(daily.next_open([],at(13,42)),("afternoon",at(14,7)))
        self.assertEqual(daily.next_open([],at(23,45)),("morning",at(9,7,22)))

    @patch("buffer_reels.query")
    @patch.dict(os.environ,IG_HANDLE="example")
    def test_schedule_in_history(self,q):
        due=at(9,7,22)
        queued=dict(id="p",text="#BriefMorning",sentAt=None,status="scheduled",dueAt=due.isoformat())
        q.side_effect=[{"account":{"organizations":[{"id":"o"}]}},
                       {"channels":[dict(id="c",name="example",service="instagram",isDisconnected=False,isLocked=False)]},
                       {"posts":{"edges":[]},"pending":{"edges":[dict(node=queued)]}}]
        rows=b.account()[1]
        self.assertFalse(rows[0]["sent"])
        self.assertTrue(daily.already_done(rows,due,"morning"))
        self.assertIn("status:[scheduled]",q.call_args.args[0])

    @patch("buffer_reels.query")
    @patch("buffer_reels.time.sleep")
    def test_queue_confirmation(self,sleep,q):
        due=at(9,7,22)
        p=dict(id="1",channelId="c",status="scheduled",dueAt=due.isoformat())
        q.return_value={"post":p}
        b.verify_queue("1","c",due)
        for change in [dict(channelId="x"),dict(status="failed"),dict(dueAt=at(9).isoformat())]:
            q.return_value={"post":dict(p,**change)}
            with self.assertRaises(RuntimeError):
                b.verify_queue("1","c",due)

    @patch("daily.datetime",wraps=datetime)
    @patch("daily.account")
    @patch("daily.load_plan")
    @patch("buffer_reels.publish")
    def test_check_again_after_render(self,publish,plan,account,clock):
        now=at(21)
        clock.now.return_value=now
        due=at(9,7,22)
        plan.return_value=dict(slot="morning",target=due.isoformat(),day="2026-12-22",
            story=dict(date=now.isoformat(),link="x",credit="test",topic="AI",source="test"),
            style=dict(hook="hook",cut="cut"),script=dict(lines=["hello"]))
        account.return_value=(("o","c"),[reel("morning",due)],None)
        daily.post()
        publish.assert_not_called()
        account.return_value=(("o","c"),[],None)
        with patch("licensed.verify"),patch("licensed.remember") as remember:
            daily.post()
        self.assertEqual(publish.call_args.kwargs["target_time"],due)
        remember.assert_called_once_with(plan.return_value)
        plan.return_value["story"]["date"]=(now-timedelta(hours=14)).isoformat()
        with self.assertRaises(ValueError):
            daily.post()

    @patch("daily.datetime",wraps=datetime)
    @patch("daily.account")
    @patch("builtins.print")
    def test_receipts_only_for_today_sent(self,log,account,clock):
        clock.now.return_value=at(21)
        first=dict(reel("afternoon",at(14,27),True),external_link="https://www.instagram.com/reel/TEST/")
        account.return_value=(("o","c"),[first,dict(first,sent=False),
            dict(first,timestamp=at(9,7,20).isoformat()),dict(first,external_link="https://example.org")],None)
        daily.receipts()
        log.assert_called_once_with("Buffer confirmed Instagram delivery",first["external_link"],"#BriefAfternoon",first["timestamp"])

    @patch.dict(os.environ,GITHUB_EVENT_NAME="workflow_dispatch",PUBLISH_CURRENT="false",FILL_QUEUE="false")
    def test_fill_requires_explicit_input(self):
        self.assertFalse(recovery.live_event())
        self.assertFalse(recovery.rolling())
        with patch.dict(os.environ,FILL_QUEUE="true"):
            self.assertTrue(recovery.live_event())
            self.assertTrue(recovery.rolling())
            with patch.dict(os.environ,GITHUB_EVENT_NAME="push"):
                self.assertFalse(recovery.live_event())
                self.assertFalse(recovery.rolling())
        with patch.dict(os.environ,PUBLISH_CURRENT="true"):
            self.assertTrue(recovery.live_event())
            self.assertFalse(recovery.rolling())

    @patch("daily.time.sleep")
    @patch("daily.generate")
    def test_transient_model_outage(self,generate,sleep):
        from urllib.error import HTTPError
        generate.side_effect=[HTTPError("example",503,"Unavailable",{},None),{"text":'{"supported":false}'}]
        self.assertFalse(daily.ask("review",{})["supported"])
        one,two=generate.call_args_list
        self.assertNotEqual(one.args[0],two.args[0])
        self.assertEqual(one.args[1:],two.args[1:])

    @patch("daily.generate")
    def test_no_retry_on_auth_or_quota(self,generate):
        from urllib.error import HTTPError
        for code in (401,403,429):
            generate.reset_mock()
            generate.side_effect=HTTPError("example",code,"unavailable",{},None)
            with self.assertRaises(HTTPError):
                daily.ask("review",{})
            generate.assert_called_once()
