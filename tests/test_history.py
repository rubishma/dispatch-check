import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import sys
import unittest
from urllib.request import build_opener, ProxyHandler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import history, robot


class History(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def test_http_and_daily(self):
        out=robot.execute(robot.offline,base=self.root)
        self.assertIn('OD002',(out/'异常日报.md').read_text(encoding='utf8'))
        with history.server(self.root,0) as srv:
            thread=Thread(target=srv.serve_forever,daemon=True)
            thread.start()
            try:
                for path in ('/health','/summary','/exceptions','/runs'):
                    with build_opener(ProxyHandler({})).open(
                            f'http://127.0.0.1:{srv.server_port}'+path,timeout=4) as response:
                        self.assertEqual(json.load(response),history.routes(self.root,path)[1])
            finally:
                srv.shutdown()
                thread.join()
        self.assertEqual(history.routes(self.root,'/summary')[1]['pending'],6)
        self.assertEqual(history.routes(self.root,'/unlisted')[0],404)
        self.assertEqual(history.mysql_export(self.root).count('INSERT INTO exception_history'),6)

    def test_failed_latest(self):
        self.assertEqual(history.routes(self.root,'/summary')[0],409)
        robot.execute(robot.offline,True,self.root)
        with self.assertRaises(ValueError):
            robot.execute(lambda u,p:None,base=self.root)
        self.assertEqual(history.routes(self.root,'/exceptions')[0],409)
        self.assertEqual([r['status'] for r in history.snapshots(self.root)],['failed','ok'])

    def test_invalid_batch(self):
        out=robot.execute(robot.offline,True,self.root)
        s=history.snapshot(out)
        self.assertEqual(s['pending'],5)
        self.assertNotIn('OD002',history.daily(s))
        (out/'downloads/orders.csv').write_text('not a sample')
        self.assertEqual(next(history.snapshots(self.root))['status'],'invalid')
        self.assertEqual(history.routes(self.root,'/summary')[0],409)
