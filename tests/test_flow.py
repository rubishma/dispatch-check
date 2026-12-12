from test_check import Fake, app
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from unittest.mock import patch
import robot, review, feishu


@patch.dict('os.environ', FS_ALLOW_EMPTY='YES')
class Flow(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder=Path(d.name)
        self.client=Fake()
        self.client.base='/tables/fake/records'
        self.client.request=lambda url: {'data':{'items':[{'field_name':k,'type':1} for k in app.FIELDS]}}

    def preview(self, out, token=None):
        return review.review(self.client,out,lambda msg:None,token)

    def test_two_batches(self):
        a=robot.execute(robot.offline,base=self.folder)
        n,t=self.preview(a)
        self.assertEqual(n,6)
        self.assertFalse(self.client.data)
        self.preview(a,t)
        self.assertEqual(self.preview(a)[0],0)
        self.client.data['OD002']['备注']='已联系仓库'
        b=robot.execute(robot.offline,True,self.folder,app.ROOT/'docs/data/round-2.csv')
        n,t=self.preview(b)
        self.assertEqual(n,1)
        self.client.data['OD002']['备注']='仓库回复'
        with self.assertRaisesRegex(ValueError,'重新预览'):
            self.preview(b,t)
        self.preview(b,self.preview(b)[1])
        self.assertEqual(self.client.data['OD002']['备注'],'仓库回复')
        self.assertEqual(self.preview(b)[0],0)
        with self.assertRaisesRegex(ValueError,'旧批次'):
            self.preview(a)

    def test_tamper(self):
        a=robot.execute(robot.offline,base=self.folder)
        n,t=self.preview(a)
        (a/'downloads/warehouse.csv').write_bytes(b'wrong')
        with self.assertRaisesRegex(ValueError,'本批'):
            self.preview(a,t)
        self.assertFalse(self.client.data)

    def test_no_approval(self):
        a=robot.execute(robot.offline,base=self.folder)
        with self.assertRaisesRegex(ValueError,'重新预览'):
            feishu.sync(self.client,apply=True,batch_dir=a)
        self.assertFalse(self.client.data)
