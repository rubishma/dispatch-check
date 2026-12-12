import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import robot
import check


class RobotTest(unittest.TestCase):
    def test_invalid_settings_stop_before_download(self):
        with TemporaryDirectory() as d, patch.object(robot, 'ROOT', Path(d)), patch.object(robot, 'execute') as run:
            config = Path(d)/'work'/'flow.local'
            config.parent.mkdir()
            for data in ('[]', '{"fixed":"true"}', '{"preview":1}', '{"fixed":null}'):
                with self.subTest(data=data):
                    config.write_text(data, encoding='utf8')
                    with self.assertRaisesRegex(ValueError, '批次配置错误'):
                        robot.main({})
            run.assert_not_called()

    def test_repair(self):
        with TemporaryDirectory() as d:
            base = Path(d)
            a = robot.execute(robot.offline, base=base)
            path = a/'核对结果'/'跟进台账.csv'
            self.assertEqual(len(check.read(path,check.FIELDS)),6)
            b = robot.execute(robot.offline, True, base, path)
            table = check.read(b/'核对结果'/'跟进台账.csv',check.FIELDS)
            self.assertEqual(table['OD002']['核对结果'],'已解除')
            self.assertEqual(len(check.read(b/'核对结果'/'异常明细.csv',check.FIELDS)),5)

    def test_missing(self):
        def missing(url, folder):
            (folder/'orders.csv').write_bytes((robot.SAMPLE/'orders.csv').read_bytes())
        with TemporaryDirectory() as d:
            base = Path(d)
            (base/'warehouse.csv').write_text('yesterday')
            with self.assertRaisesRegex(ValueError,'warehouse'):
                robot.execute(missing,base=base)
            self.assertFalse(list(base.rglob('跟进台账.csv')))

    def test_stale(self):
        with TemporaryDirectory() as d:
            def stale(url, folder):
                robot.offline(url,folder)
                (folder/'warehouse.csv').write_bytes((robot.SAMPLE/'fixed.csv').read_bytes())
            with self.assertRaisesRegex(ValueError,'本批'):
                robot.execute(stale,base=Path(d))
