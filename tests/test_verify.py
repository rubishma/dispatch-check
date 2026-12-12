from unittest import TestCase
from unittest.mock import Mock, patch
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import verify_feishu as v
from check import FIELDS


class Verify(TestCase):
    def test_schema(self):
        client=Mock()
        client.base='/tables/tbl/records'
        fields=[dict(field_name=f,type=1) for f in FIELDS]
        client.request.return_value={'data':{'items':fields}}
        v.schema(client)
        fields[0]['type']=2
        with self.assertRaises(ValueError):
            v.schema(client)

    @patch('verify_feishu.sleep')
    def test_delayed(self,sleep):
        client=Mock()
        row=dict(订单号='OD002',核对结果='已解除',备注='保留')
        client.rows.side_effect=[[],[{'fields':row}]]
        v.verify(client,{'OD002':row},lambda t:None)
        self.assertEqual(client.rows.call_count,2)
        client.write.assert_not_called()

    @patch('verify_feishu.sleep')
    def test_changed_note(self,sleep):
        client=Mock()
        row=dict(订单号='OD002',核对结果='已解除',备注='保留')
        client.rows.return_value=[{'fields':dict(row,备注='另有修改')}]
        with self.assertRaises(RuntimeError):
            v.verify(client,{'OD002':row})
        client.write.assert_not_called()
