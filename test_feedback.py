from datetime import datetime,timedelta
import unittest
from unittest.mock import patch
import growth as g


class FeedbackTests(unittest.TestCase):
    now=datetime(2026,12,21,21,tzinfo=g.IST)

    def post(self,n,age=None,**metrics):
        return dict(id=str(n),sent=True,duration=30,media_product_type="REELS",
            timestamp=(self.now-timedelta(days=age if age is not None else 1.1+n*.30)).isoformat(),
            caption=" ".join((g.HOOKS[n%2],g.CUTS[n%2],g.TOPICS[n%3])),
            metrics=[dict(type=k,value=v) for k,v in metrics.items()])

    def test_noisy_small_account(self):
        rows=[self.post(i,views=v) for i,v in enumerate([1,2,0,3,5,1])]
        self.assertEqual(g.feedback(rows,self.now)["state"],"explore")
        self.assertIsNone(g.feedback(rows[:5],self.now)["hook"])

    def test_drop_and_real_cover_change(self):
        rows=[self.post(i,views=v) for i,v in enumerate([12,10,300,50,55,60])]
        style=g.choose("evening",list(reversed(rows)),self.now)
        self.assertEqual(style["state"],"discovery")
        edit=g.apply_edit(style,dict(pace="steady"))
        self.assertTrue(edit["reverse_cover"])
        self.assertGreater(edit["opening"],.4)

    def test_under_100_reach(self):
        rows=[self.post(i,views=40 if i%2 else 10,reach=9) for i in range(6)]
        self.assertEqual(g.feedback(rows,self.now)["hook"],g.HOOKS[1])
        self.assertEqual(g.feedback([self.post(i,reach=40 if i%2 else 10) for i in range(6)],self.now)["hook"],g.HOOKS[1])

    def test_bad_retention_changes_pace(self):
        rows=[self.post(i,averageTimeWatched=6) for i in range(3)]
        style=g.choose("evening",rows,self.now)
        self.assertEqual(style["state"],"retention")
        self.assertEqual(style["cut"],g.CUTS[1])
        edit=g.apply_edit(style,dict(pace="snappy"))
        self.assertEqual((edit["pace"],edit["transition"]),("steady","cut"))
        self.assertLess(edit["opening"],1)

    def test_missing_is_not_zero(self):
        rows=[self.post(i,follows=0) for i in range(3)]
        self.assertEqual(g.feedback(rows,self.now)["state"],"conversion")
        rows[-1]["metrics"]=[]
        self.assertEqual(g.feedback(rows,self.now)["state"],"explore")

    def test_lookahead_no_future_data(self):
        rows=[self.post(i,age=.9,follows=0,views=5) for i in range(3)]
        style=g.choose("morning",rows,self.now+timedelta(hours=14),measured_at=self.now)
        self.assertEqual(style["state"],"explore")
        rows=[dict(self.post(i,follows=0),sent=False) for i in range(3)]
        self.assertEqual(g.feedback(rows,self.now)["signals"],[])

    def test_no_comparison_across_age_bands(self):
        rows=[self.post(i,age=2 if i<3 else 12,views=10 if i<3 else 70) for i in range(6)]
        self.assertEqual(g.feedback(rows,self.now)["state"],"explore")
        self.assertIsNone(g.feedback(rows,self.now)["hook"])

    def test_override_creator_pace(self):
        for pace,tag in zip(("snappy","steady"),g.CUTS):
            edit=g.apply_edit(dict(cut=tag,state="explore"),dict(pace="unknown"))
            self.assertEqual(edit["pace"],pace)
