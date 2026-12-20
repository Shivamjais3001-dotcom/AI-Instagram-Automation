import unittest
from unittest.mock import patch
from datetime import datetime,timedelta
import growth as g
import buffer_reels as b
from tempfile import TemporaryDirectory
from pathlib import Path


class Analysis(unittest.TestCase):
    now=datetime(2026,12,21,10,tzinfo=g.IST)

    def sample(self,i,age=2):
        v=i%2
        return dict(id=str(i),duration=30,sent=True,
                    timestamp=(self.now-timedelta(days=age)).isoformat(),
                    caption=g.HOOKS[v]+" "+g.CUTS[v],
                    metrics=[dict(type=k,value=x) for k,x in
                             dict(reach=500, follows=v*2, saves=6, shares=3,
                                  averageTimeWatched=20-10*v).items()])

    def test_no_data(self):
        self.assertEqual(g.analyse([], self.now)["follows_by_publish_week"],[None,None])
        self.assertIsNone(g.analyse([self.sample(i) for i in range(5)],self.now)["hook"])

    def test_exclusions(self):
        rows=[self.sample(i) for i in range(5)]
        for last in [self.sample(5,.2),self.sample(5,16),self.sample(1),
                     dict(self.sample(5),sent=False),dict(self.sample(5),metrics=[])]:
            self.assertIsNone(g.analyse(rows+[last], self.now)["hook"])

    def test_invite(self):
        self.assertTrue(g.analyse([self.sample(i) for i in (0,2,4)], self.now)["invite"])
        self.assertFalse(g.analyse([],self.now)["invite"])

    def test_signal(self):
        data=g.analyse([self.sample(i) for i in range(6)]+[self.sample(7,9)],self.now)
        self.assertEqual(data["hook"],g.HOOKS[1])
        self.assertEqual(data["cut"],g.CUTS[0])
        self.assertEqual(data["follows_by_publish_week"],[6,2])

    def test_zero_missing_and_replays(self):
        post=self.sample(0)
        self.assertEqual(g.measurements(post)["conversion"],0)
        post["metrics"][0]["value"]=99
        self.assertNotIn("conversion",g.measurements(post))
        post["duration"]=10
        self.assertNotIn("watch_fraction",g.measurements(post))
        post["duration"]=21
        post["metrics"][-1]["value"]=30
        self.assertEqual(g.measurements(post)["watch_fraction"],1)

    @patch("buffer_reels.account",return_value=(None,[],None))
    def test_cache(self,account):
        with TemporaryDirectory() as tmp,patch.object(g,"FILE",Path(tmp)/"choices.json"):
            g.nightly()
            self.assertEqual(set(g.json.loads(g.FILE.read_text())),{"day","hook","cut","topic","invite"})
            g.FILE.write_text('{"day":"2026-12-20","hook":"#TechUpdate","cut":"#QuickCuts","topic":"#AIBrief"}')
            self.assertEqual(g.choose("morning",[],self.now)["topic"],"#AIBrief")
            self.assertIsNone(g.choose("morning",[],self.now+timedelta(days=1))["topic"])

    @patch.dict("os.environ",IG_HANDLE="example")
    @patch("buffer_reels.query")
    def test_buffer(self,q):
        post=dict(id="p",text="#BriefMorning",status="sent",sentAt=self.now.isoformat(),
                  assets=[{"video":{"durationMs":26440}}],metrics=[])
        q.side_effect=[{"account":{"organizations":[{"id":"o"}]}},
                       {"channels":[dict(id="c",name="example",service="instagram",isDisconnected=False,isLocked=False)]},
                       {"posts":{"edges":[dict(node=post)]}}]
        data=b.account()[1][0]
        self.assertTrue(data["sent"])
        self.assertEqual(data["duration"],26.44)
