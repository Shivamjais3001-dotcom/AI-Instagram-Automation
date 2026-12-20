import unittest
from datetime import datetime,timedelta
from unittest.mock import patch
import daily


class DailyTests(unittest.TestCase):
    def test_schedule(self):
        self.assertEqual(len(daily.SLOTS),3)

    @patch('daily.ask',return_value={'picks':[{'index':i,'topic':'Tech'} for i in [0,0,8,1,2,3]]})
    def test_shortlist(self,ask):
        rows=[{'link':f'https://example.org/{i}'} for i in range(5)]
        got=daily.shortlist(rows,[{'caption':rows[0]['link']}],{})
        self.assertEqual([s['link'] for s in got],[s['link'] for s in rows[1:4]])

    def test_slot_limit(self):
        now=datetime.now(daily.IST)
        media=[dict(media_product_type='REELS',timestamp=now.isoformat(),caption='#BriefMorning')]
        self.assertTrue(daily.already_done(media,now,'morning'))
        self.assertFalse(daily.already_done(media,now,'evening'))
        self.assertTrue(daily.already_done(media*3,now,'evening'))

    @patch('daily.graph',return_value={'data':[{'name':k,'values':[{'value':v}]} for k,v in
                                                 [('reach',500),('saved',8),('shares',2)]]})
    def test_audience_threshold(self,graph):
        now=datetime.now(daily.IST)
        posts=[dict(media_product_type='REELS',timestamp=(now-timedelta(days=2)).isoformat(),
                    caption='#ToolBrief',id=str(i)) for i in range(3)]
        self.assertEqual(daily.audience(posts[:2],now),{})
        self.assertEqual(daily.audience(posts,now),{'Tools':20.0})

    @patch.dict('os.environ',IG_USER_ID='123',IG_HANDLE='example')
    @patch('daily.graph',return_value={'username':'another'})
    def test_wrong_account(self,graph):
        with self.assertRaises(ValueError):
            daily.account()

    @patch.dict('os.environ',VOICE_REF_B64='')
    def test_missing_reference(self):
        from personal_voice import synthesize
        with self.assertRaises(RuntimeError):
            synthesize()

    def test_voice_timing(self):
        for duration in (18.5,19.7,21,33,41,42.4,46):
            tempo=daily.narration_tempo(duration)
            self.assertTrue(.88 <= tempo <= 1.13)
            self.assertTrue(20.9 <= duration/tempo <= 41.1)
        for duration in (12,60):
            with self.assertRaises(ValueError):
                daily.narration_tempo(duration)
