from unittest import TestCase
from unittest.mock import patch
from datetime import datetime
import os
import recovery as r
import daily
import buffer_reels as b


class RecoveryTests(TestCase):
    def moment(self,h,m=0):
        return datetime(2026,12,21,h,m,tzinfo=daily.IST)

    @patch.dict(os.environ,GITHUB_EVENT_NAME="schedule")
    def test_windows(self):
        for cron,slot in (r.PRIMARY | r.BACKUP).items():
            with patch.dict(os.environ,CRON=cron):
                t=self.moment({"noon":12,"dusk":18,"morning":10,"afternoon":15,"evening":21}[slot])
                self.assertEqual(r.slot_for(t),slot)
                self.assertIsNone(r.slot_for(self.moment(3)))
                self.assertTrue(daily.already_done([dict(timestamp=t.isoformat(),
                    media_product_type="REELS",caption="#Brief"+slot.title(),sent=False)],t,slot))

    @patch.dict(os.environ,GITHUB_EVENT_NAME="workflow_dispatch",PUBLISH_CURRENT="false")
    def test_opt_in(self):
        self.assertEqual(r.slot_for(self.moment(15)),"preview")
        with patch.dict(os.environ,PUBLISH_CURRENT="true"):
            self.assertEqual(r.slot_for(self.moment(15)),"afternoon")
            with patch.dict(os.environ,GITHUB_EVENT_NAME="push"):
                self.assertFalse(r.live_event())

    @patch("daily.outline",side_effect=[None,{"lines":["ok"]}])
    def test_retry(self,outline):
        story={"title":"sample"}
        self.assertEqual(daily.prepare_story([story],{},[],self.moment(15))[0],story)
        self.assertEqual(outline.call_count,2)

    def test_reviewed_lessons(self):
        rows=[]
        for i in range(4):
            s,v=r.lesson(rows,self.moment(15))
            self.assertTrue(s["educational"])
            self.assertEqual([len(v[k]) for k in ("lines","voice","headings")],[4]*3)
            rows.append({"caption":s["link"]})
        with self.assertRaises(RuntimeError):
            r.lesson(rows,self.moment(15))

    @patch.dict(os.environ,BUFFER_API_KEY="test")
    @patch("buffer_reels.call",side_effect=TimeoutError())
    def test_no_mutation_retry(self,call):
        with self.assertRaises(TimeoutError):
            b.query("mutation { createPost }")
        self.assertEqual(call.call_count,1)
