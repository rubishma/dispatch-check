import sys
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import check as app
import feishu


class Fake:
    def __init__(self):
        self.data = {}
        self.fail = False

    def rows(self):
        for k, v in self.data.items():
            yield dict(record_id=k, fields=v.copy())

    def write(self, key, values):
        if key:
            assert not set(values).intersection(app.FIELDS[4:])
            self.data[key].update(values)
        else:
            assert values[app.KEY] not in self.data
            self.data[values[app.KEY]] = values.copy()
        if self.fail:
            raise TimeoutError


@patch.dict(os.environ, {'FS_ALLOW_EMPTY':'YES'})
class Test(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.client = Fake()

    def sync(self, fixed=False, apply=True):
        return feishu.sync(self.client, fixed, apply, lambda msg: None)

    def test_demo(self):
        app.demo(self.path)
        def load(n):
            return app.read(next(self.path.glob(f'0{n}*/*.csv'.replace('*.csv','跟进台账.csv'))), app.FIELDS)
        first, second, third = map(load, (1,2,3))
        self.assertEqual(set(first), {'OD002','OD009','OD017','OD025','OD003','OD021'})
        self.assertEqual({k for k,r in first.items() if r['异常类型']==app.EMPTY}, {'OD003','OD021'})
        self.assertEqual(len(second),6)
        self.assertEqual(len(third),6)
        self.assertEqual([k for k,r in third.items() if r['核对结果']=='已解除'],['OD002'])
        for name in app.FIELDS[5:]:
            self.assertEqual(second['OD002'][name], third['OD002'][name])
        self.assertEqual(third['OD002']['备注'],'已联系仓库')

    def test_invalid(self):
        path = self.path/'orders.csv'
        for line in [',2026-12-12 12:00', 'OD001,2026-12-12 12:00','OD031,INVALID']:
            path.write_text((app.SAMPLE/'orders.csv').read_text(encoding='utf-8-sig').strip()+'\n'+line, encoding='utf8')
            with self.subTest(line=line), self.assertRaises(ValueError):
                app.read(path, [app.KEY,app.DUE])

    def test_missing_column(self):
        with self.assertRaisesRegex(ValueError,'运单号'):
            app.read(app.SAMPLE/'bad.csv', [app.KEY,app.WAY])

    def test_extra(self):
        with self.assertRaises(ValueError):
            app.classify({}, {'OD050':{}},app.AT)

    def test_absent(self):
        old = {'OD001':{'核对结果':'未解除'}}
        self.assertEqual(app.reconcile({}, {}, old, app.AT),old)

    def test_remote(self):
        self.assertEqual(self.sync(apply=False),6)
        self.assertFalse(self.client.data)
        self.assertEqual(self.sync(),6)
        self.client.data['OD002']['备注']='备注'
        self.assertEqual(self.sync(),0)
        self.assertEqual(self.sync(True),1)
        self.assertEqual(self.client.data['OD002']['备注'],'备注')
        self.assertEqual(self.sync(True),0)

    def test_timeout(self):
        self.client.fail=True
        with self.assertRaises(TimeoutError):
            self.sync()
        self.client.fail=False
        self.assertEqual(self.sync(),5)

    def test_permission(self):
        self.client.rows = lambda: (_ for _ in ()).throw(PermissionError())
        with self.assertRaises(PermissionError):
            self.sync()
        self.assertFalse(self.client.data)

    def test_duplicate(self):
        self.sync()
        self.client.data['other']=self.client.data['OD002']
        with self.assertRaises(ValueError):
            self.sync()

    def test_empty(self):
        os.environ.pop('FS_ALLOW_EMPTY')
        with self.assertRaises(ValueError):
            self.sync()


    def test_placeholder_rows(self):
        self.client.data['blank']={}
        self.client.data['blank2']={'备注':''}
        self.assertEqual(self.sync(),6)
        self.assertEqual(self.sync(),0)
        self.assertEqual(self.sync(True),1)
        self.assertEqual(self.client.data['blank'],{})

    def test_note_without_key(self):
        self.client.data['partial']={'备注':'只有备注'}
        with self.assertRaises(ValueError):
            self.sync()
        self.assertEqual(len(self.client.data),1)

    def test_hide_one(self):
        self.sync()
        del self.client.data['OD003']
        with self.assertRaisesRegex(ValueError,'不可见'):
            self.sync()
        self.assertEqual(len(self.client.data),5)
        self.client._attempt = {}
        with self.assertRaisesRegex(ValueError,'不完整'):
            self.sync()

    def test_old_after_repair(self):
        self.sync()
        self.sync(True)
        for state in (self.client._attempt, {}):
            self.client._attempt = state
            with self.assertRaisesRegex(ValueError,'旧批次'):
                self.sync()
        self.assertEqual(self.client.data['OD002']['核对结果'],'已解除')

    def test_no_blind_retry(self):
        self.client.checkpoint = self.path/'checkpoint.json'
        self.client.fail=True
        with self.assertRaises(TimeoutError):
            self.sync()
        # Another process gets an empty read after an ambiguous write.
        fresh=Fake()
        fresh.checkpoint=self.client.checkpoint
        with self.assertRaisesRegex(ValueError,'不可见'):
            feishu.sync(fresh,apply=True)
        self.assertFalse(fresh.data)
