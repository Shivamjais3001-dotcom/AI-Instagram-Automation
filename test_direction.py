from unittest import TestCase
from unittest.mock import patch,Mock
from lessons import LESSONS
import graphics
import direction
import buffer_reels
import os

def make(i,online=False):
    item=LESSONS[i]
    return direction.direct(dict(title=item["title"],link=item["url"],educational=True),
                            dict(lines=item["script"]),"2026-12-22","morning",False,online)

class Edits(TestCase):
    def test_covers_and_scenes(self):
        edits=[make(i) for i in range(4)]
        self.assertEqual([x["shots"][0] for x in edits],["pages","bill","search","split"])
        self.assertEqual(len(set(x["cover"][0] for x in edits)),4)
        for kind in direction.REFERENCES:
            e=dict(edits[0],shots=[kind]*4,lesson=False)
            sections=[(i*6,'Topic') for i in range(4)]
            frames=[graphics.frame(e,sections,[(0,"Test")],"test",24,t) for t in (.4,4,11,17,21)]
            self.assertEqual(frames[0].size,(720,1280))
            self.assertNotEqual(frames[0].tobytes(),frames[1].tobytes())

    @patch.dict(os.environ,GEMINI_API_KEY='mock')
    @patch('direction.review')
    def test_reference_cannot_change_content(self,review):
        review.return_value=dict(pace='snappy',framing='wide',transition='wipe',title='Wrong')
        edit=make(1,True)
        self.assertEqual(edit['pace'],'snappy')
        self.assertNotIn('Wrong',str(edit))
        self.assertEqual(edit['cover'],make(1)['cover'])
        review.side_effect=TimeoutError()
        self.assertIsNone(make(2,True)['reference'])

    @patch.dict(os.environ,BUFFER_API_KEY='mock',AUTO_PUBLISH='yes',GITHUB_EVENT_NAME='schedule')
    @patch('buffer_reels.verify_delivery')
    @patch('buffer_reels.call')
    def test_cover_timestamp(self,call,verify):
        path=Mock()
        path.name='reel.mp4'
        path.stat.return_value.st_size=4
        path.read_bytes.return_value=b'test'
        call.side_effect=[dict(type="video",status="ready",id="a"),{"data":{"createPost":{"post":{"id":"b"}}}}]
        buffer_reels.publish(("o","c"),path,"caption")
        self.assertIn(b"thumbnailOffset:400",call.call_args.args[2])
        self.assertIn(b"isAiGenerated:true",call.call_args.args[2])
