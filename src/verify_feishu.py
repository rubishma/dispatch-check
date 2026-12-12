"""保护模拟表，写入后仅回读，不重试写入。"""
from time import sleep
from check import FIELDS, KEY, EMPTY, LATE


def schema(client):
    url = client.base.rsplit('/',1)[0] + '/fields?page_size=100'
    data = client.request(url)['data']
    fields = data['items']
    if (data.get('has_more') or len(fields) != len(FIELDS) or
            {item['field_name'] for item in fields} != set(FIELDS) or
            any(item['type'] != 1 for item in fields)):
        raise ValueError('请使用项目专用测试表，确认八个列名和文本类型')


def verify(client, expected, log=print):
    for delay in (0, 1, 2):
        sleep(delay)
        rows = [r['fields'] for r in client.rows() if any(r['fields'].values())]
        actual = {r.get(KEY):r for r in rows}
        if len(rows) != len(actual):
            raise ValueError('回读发现重复订单，请人工核查')
        if actual.keys() != expected.keys():
            continue
        if any((actual[k].get(f) or '') != (record.get(f) or '')
               for k,record in expected.items() for f in FIELDS):
            continue
        pending = [r for r in rows if r['核对结果']=='未解除']
        log('回读一致，历史 %d，待催仓 %d，待补单号 %d，未解除 %d' %
            (len(rows),sum(r['异常类型']==LATE for r in pending),
             sum(r['异常类型']==EMPTY for r in pending),len(pending)))
        return
    raise RuntimeError('回读不一致，可能存在延迟或人工变更，请检查原表，禁止直接重写')
