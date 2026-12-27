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
        script=dict(topic="AI",frames=[3,8,14,19],lines=["Demo example here now "*4]*4,voice=["परीक्षण"]*4,headings=["Demo"]*4)
        model.side_effect=[dict(script,suitable=True,frames=[0]*4),dict(script,suitable=True,frames=[0,1,2,3]),{"supported":True}]
        self.assertEqual(l.script_for({"snippet":{"title":"X","description":"Y"}},[{}]*24,{"state":"test"}),script)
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
