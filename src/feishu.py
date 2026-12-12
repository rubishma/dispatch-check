"""只处理固定模拟数据，在专用测试表上串行执行。"""
import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from datetime import datetime
from verify_feishu import schema, verify

from check import (read, classify, reconcile, SAMPLE, ROOT, AT, KEY, DUE,
                   WAY, FIELDS, csv)


class Client:
    def __init__(self):
        env = os.environ
        self.token = ''
        self.base = '/bitable/v1/apps/{}/tables/{}/records'.format(
            env['FS_BASE'], env['FS_TABLE'])
        auth = self.request('/auth/v3/tenant_access_token/internal', {
            'app_id': env['FS_APP_ID'], 'app_secret': env['FS_APP_SECRET']})
        self.token = auth['tenant_access_token']

    def request(self, path, payload=None):
        headers = {'Content-Type': 'application/json; charset=utf-8'}
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        body = None if payload is None else json.dumps(payload).encode()
        req = Request('https://open.feishu.cn/open-apis'+path, body, headers)
        with urlopen(req, timeout=12) as response:
            obj = json.load(response)
        if obj.get('code') != 0:
            raise RuntimeError('飞书错误码 ' + str(obj.get('code')))
        return obj

    def rows(self):
        params = {'page_size': 100}
        while True:
            data = self.request(self.base+'?'+urlencode(params))['data']
            yield from data.get('items', [])
            if not data['has_more']:
                return
            params['page_token'] = data['page_token']

    def write(self, record_id, values):
        item = {'fields': values}
        action = 'batch_create'
        if record_id:
            item['record_id'] = record_id
            action = 'batch_update'
        self.request(self.base+'/'+action, {'records':[item]})


def sync(client, fixed=False, apply=False, log=print):
    orders = read(SAMPLE/'orders.csv', [KEY,DUE])
    wh = read(SAMPLE/('fixed.csv' if fixed else 'warehouse.csv'), [KEY,WAY])
    result = classify(orders, wh, AT)
    old, ids = {}, {}
    for rec in client.rows():
        fields = rec['fields']
        if not any(fields.values()):
            continue
        key = fields.get(KEY)
        if key not in orders or key in ids:
            raise ValueError('测试表含缺单号的非空行、非样例或重复订单，请检查')
        ids[key] = rec['record_id']
        old[key] = fields
    if not ids and (fixed or os.getenv('FS_ALLOW_EMPTY') != 'YES'):
        raise ValueError('表为空，请先核对读取权限；仅首次确认空表后设置 FS_ALLOW_EMPTY=YES')
    new = reconcile(orders, result, old, AT)
    changes = []
    for key, row in new.items():
        values = row if key not in ids else {
            k: row[k] for k in FIELDS[1:4] if row.get(k) != old[key].get(k)}
        if values:
            changes.append((key, values))
    log(f'可见 {len(ids)} 条，拟变更 {len(changes)} 条')
    for key, values in changes:
        log(key + (' 更新' if key in ids else ' 新增'))
        if apply:
            try:
                client.write(ids.get(key), values)
            except Exception:
                log(key + ' 写入待确认，停止后续写入。先查看飞书并重新预览')
                raise
            log(key + ' 接口返回成功')
    if apply:
        verify(client, new, log)
    return len(changes)


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--fixed', action='store_true')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--prompt',action='store_true')
    args = parser.parse_args()
    if args.prompt:
        from getpass import getpass
        for name in ('FS_APP_ID','FS_BASE','FS_TABLE','FS_APP_SECRET'):
            if not os.getenv(name):
                os.environ[name] = getpass(name+' (hidden): ').strip()
    folder = ROOT/'outputs'
    folder.mkdir(exist_ok=True)
    path = folder/datetime.now().strftime('sync-%Y%m%d-%H%M%S-%f.log')
    def log(message):
        print(message)
        with path.open('a', encoding='utf8') as stream:
            print(message, file=stream)
    try:
        client = Client()
        schema(client)
        log('专用测试表八列检查通过')
        sync(client, args.fixed, args.apply, log)
    except (ValueError, RuntimeError) as exc:
        log(str(exc))
        return 1
    except Exception as exc:
        log('同步中止，请检查配置、权限、网络及字段。错误类型 ' + type(exc).__name__)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
