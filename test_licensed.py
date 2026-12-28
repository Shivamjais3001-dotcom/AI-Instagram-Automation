import unittest
from unittest.mock import patch
from datetime import datetime,timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
import daily, licensed as l, recovery


class LicensedTests(unittest.TestCase):
    now=datetime(2026,12,27,9,7,tzinfo=daily.IST)

    def test_slots(self):
        self.assertEqual([t.hour for _,t in recovery.candidates(self.now)],[9,11,14,17,20])
        for h,name in recovery.HOURS.items():
            self.assertEqual(recovery.window(self.now.replace(hour=h)),name)

    @patch.dict("os.environ",YOUTUBE_API_KEY="")
    def test_no_original_fallback(self):
        with TemporaryDirectory() as d,patch("recovery.lesson") as fallback:
            self.assertIsNone(l.select([],self.now,self.now,{},Path(d)))
            fallback.assert_not_called()

    def test_no_youtube_streams(self):
        for url in ["https://youtube.com/watch?v=123","https://upload.wikimedia.org.evil.com/demo.mp4","file:///data"]:
            self.assertFalse(l.source_url(url))

    @patch("licensed.youtube")
    def test_current_licensed_only(self,api):
        def item(i,views,license="creativeCommon",age=3):
            return dict(id=str(i),snippet=dict(liveBroadcastContent="none",publishedAt=(self.now-timedelta(hours=age)).isoformat()),
                        statistics=dict(viewCount=views),status=dict(license=license,privacyStatus="public"))
        api.side_effect=[[{"id":{"videoId":"a"}}],[item(1,7),item(2,900,"other"),item(3,40),item(4,450,age=27)]]
        self.assertEqual([v["id"] for v in l.discover(self.now,self.now)],["3","1"])

    @patch("licensed.time.sleep")
    @patch("licensed.get")
    def test_two_license_checks(self,get,sleep):
        meta={"LicenseShortName":{"value":"CC BY 4.0"},"LicenseUrl":{"value":l.BY},"Artist":{"value":"Example"}}
        page={"imageinfo":[dict(extmetadata=meta,mime="video/webm",size=200,height=720,url="https://upload.wikimedia.org/wikipedia/commons/a/ab/Test.webm",descriptionurl="https://commons.wikimedia.org/wiki/File:Test.webm")],
              "revisions":[{"slots":{"main":{"content":"|source=https://www.youtube.com/watch?v=abcdefghijk"}}}]}
        get.return_value={"query":{"search":[{"pageid":1}],"pages":[page]}}
        self.assertIn("abcdefghijk",l.commons_matches(["abcdefghijk"]))
        self.assertFalse(l.commons_matches(["otherid1234"]))
        meta["LicenseShortName"]["value"]="CC BY-ND 4.0"
        self.assertFalse(l.commons_matches(["abcdefghijk"]))

    @patch("licensed.model")
    @patch("licensed.highlights",return_value=[3,8,14,19])
    def test_review_retry(self,picks,model):
        lines=l.lab_explainer([{}]*24)["voice"]
        script=dict(zip(["hook","mechanism","example","takeaway"],lines),suitable=True)
        model.side_effect=[ValueError("invalid JSON"),script,{"supported":True}]
        result=l.script_for({"snippet":{"title":"X","description":"Y"}},[{}]*24,{"state":"test"})
        self.assertEqual(result["voice"],lines)
        self.assertEqual(model.call_count,3)

    def test_topic_cue_never_downloads_standard_youtube(self):
        rows={"abc":{"snippet":{"title":"Robots"},"status":{"license":"youtube"}}}
        item=("url","page","author",l.BY,"demo")
        with patch.object(l,"commons_matches",return_value={}) as exact,patch.object(l,"related",return_value=[item]):
            self.assertEqual(l.shortlist(rows,{}),{"abc":(*item,True)})
            exact.assert_called_once_with([])
            self.assertEqual(l.shortlist(rows,[{"caption":"page"}]),{})

    def test_unsuitable_and_media_url(self):
        with self.assertRaises(l.Reject):
            l.validate({"suitable":False},24)
        self.assertTrue(l.source_url("https://upload.wikimedia.org/wikipedia/commons/2/2c/demo.webm?download=1"))
        self.assertFalse(l.source_url("https://upload.wikimedia.org/other/demo.webm?download=1"))

    @patch("licensed.get")
    def test_model_cannot_call_paid_api(self,get):
        get.return_value={"message":{"content":'{"supported":true}'}}
        self.assertTrue(l.model([{"text":"check"}],0,review=True)["supported"])
        url,headers,payload=get.call_args.args
        self.assertEqual(url,"http://127.0.0.1:11434/api/chat")
        self.assertEqual(set(headers),{"Content-Type"})
        self.assertNotIn(b"cloud",payload)

    @patch("licensed.highlights",return_value=[2,8,14,20])
    def test_lab_script(self,_):
        script=l.lab_explainer([{}]*24)
        self.assertEqual(len(script["voice"]),4)
        self.assertIn("X-ray",script["lines"][1])

    def test_tight_cuts_never_overlap(self):
        lengths=[10,10,10,10]
        starts=l.cuts(48,[20,2,9,14],lengths)
        self.assertLess(max(starts)+10,48)
        self.assertTrue(all(y-x>=9.999 for x,y in zip(sorted(starts),sorted(starts)[1:])))

    @patch("licensed.highlights",return_value=[2,8,14,20])
    @patch("licensed.model")
    def test_guide_needs_visual_approval(self,model,picks):
        from explainers import guide
        lines=guide("Rocket launch.webm",[])
        self.assertIsNone(guide("Rocket launch.webm",[{"caption":lines[0]}]))
        model.return_value={"supported":False}
        with self.assertRaises(l.Reject):
            l.script_for({"snippet":{"title":"rocket"}},[{}]*24,{},lines)
        model.return_value={"supported":True}
        self.assertEqual(l.script_for({"snippet":{"title":"rocket"}},[{}]*24,{},lines)["voice"],lines)
        self.assertTrue(model.call_args.kwargs["review"])

    def test_batch_reserves_three_separate_slots(self):
        import batch
        import os
        import json
        snapshot=(("o","c"),[],None)
        def simulate(slot,seen):
            n=len(seen[1])
            batch.daily.OUT.mkdir(exist_ok=True,parents=True)
            (batch.daily.OUT/"plan.json").write_text(json.dumps(dict(story=dict(link=str(n),footage="foo"),script=dict(lines=["hook"]),slot=str(n),target="2099-12-27T20:07:00+05:30")))
        with TemporaryDirectory() as tmp,patch.dict(os.environ,BUFFER_API_KEY="test",GITHUB_EVENT_NAME="schedule",ROLLING_QUEUE="yes"),patch.object(batch,"ROOT",Path(tmp)),patch.object(daily,"OUT",Path(tmp)),patch("daily.account",return_value=snapshot) as get,patch("daily.plan",side_effect=simulate):
            batch.plan_batch()
            self.assertEqual(len({m["caption"] for m in snapshot[1]}),3)
            get.assert_called_once()

    def test_history_has_no_plaintext_and_expires(self):
        with TemporaryDirectory() as d,patch.object(l,"HISTORY",Path(d)/"list.json"):
            with patch("licensed.time.time",return_value=1700000000):
                l.remember({"story":{"footage":"footage-url"},"script":{"lines":["private hook"]}})
                self.assertNotIn("private",l.HISTORY.read_text())
                self.assertIn(l.fingerprint("footage-url"),l.history())
            with patch("licensed.time.time",return_value=1700000000+36*86400):
                self.assertEqual(l.history(),{})
