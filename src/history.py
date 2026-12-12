"""Local, read-only reports for sealed simulation batches."""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import batch
from check import ROOT, KEY, AT, LATE, EMPTY, OK, WAIT, classify

ID = re.compile(r'rpa-[0-9]{8}-[0-9]{6}-[0-9]{6}')


def snapshot(folder):
    if not ID.fullmatch(folder.name):
        raise ValueError('无效批次名')
    when = datetime.strptime(folder.name, 'rpa-%Y%m%d-%H%M%S-%f')
    result = dict(id=folder.name, started=when.isoformat(timespec='seconds'))
    if (folder/'failed.json').is_file():
        return dict(result, status='failed')
    orders, wh, fixed, _ = batch.load(folder)
    states = classify(orders, wh, AT)
    pending = [{'order': k, 'issue': v} for k,v in states.items() if v in (LATE, EMPTY)]
    counts = {label:list(states.values()).count(label) for label in (OK, WAIT, LATE, EMPTY)}
    return dict(result, status='ok', version=2 if fixed else 1, orders=len(orders),
                shipped=len(wh), pending=len(pending), counts=counts, exceptions=pending)


def snapshots(root):
    for folder in sorted(root.glob('rpa-*'), reverse=True):
        if not ID.fullmatch(folder.name) or not folder.is_dir() or folder.is_symlink():
            continue
        if not any((folder/n).is_file() for n in ('batch.json','failed.json')):
            continue
        try:
            yield snapshot(folder)
        except (OSError, ValueError, KeyError, TypeError):
            yield {'id':folder.name, 'status':'invalid'}


def daily(item):
    if item['status'] != 'ok':
        raise ValueError('本批未成功，不能生成正常日报')
    c = item['counts']
    lines = ['# 发货异常日报（模拟）', '', '批次 '+item['id']+'　核对时点 '+AT+' 北京时间',
             '', f"核对 {item['orders']} 笔订单、{item['shipped']} 条出库记录。"
             f"通过 {c[OK]} 单，尚未超时 {c[WAIT]} 单，另有 {item['pending']} 单需要跟进。", '']
    for issue in (LATE, EMPTY):
        keys = [r['order'] for r in item['exceptions'] if r['issue']==issue]
        lines.append(f"- {issue} {len(keys)} 单　"+('、'.join(keys) or '无'))
    lines += ['', '先向仓库核实超时订单，再向跟单员补收缺失的运单号。未匹配到记录不等于确认漏发。',
              '以上为本批下载结果，飞书写入状态请另看预览日志。']
    return '\n'.join(lines)+'\n'


def routes(root, path):
    if path=='/health':
        return 200, {'status':'ok'}
    if path not in ('/runs','/summary','/exceptions'):
        return 404, {'error':'not found'}
    if path=='/runs':
        return 200, [{k:v for k,v in r.items() if k not in ('counts','exceptions')}
                     for r in snapshots(root)]
    latest = next(snapshots(root), None)
    if not latest or latest['status']!='ok':
        return 409, {'error':'没有可用的最新批次，请查看 /runs'}
    if path=='/exceptions':
        return 200, {'id':latest['id'], 'exceptions':latest['exceptions']}
    return 200, {k:v for k,v in latest.items() if k!='exceptions'}


def server(root, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}',
                                                f'localhost:{self.server.server_port}'):
                return self.send_error(403)
            code, data = routes(root, self.path)
            raw = json.dumps(data,ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
    return HTTPServer(('127.0.0.1',port), Handler)


def mysql_export(root):
    # Insert only validated sample IDs, enums and numbers. No notes or API credentials.
    lines = [(ROOT/'sql/history.sql').read_text(encoding='utf8'), 'START TRANSACTION;']
    for r in snapshots(root):
        key = r['id']
        status = r['status']
        pending = r.get('pending','NULL')
        lines.append(f"INSERT INTO run_history VALUES ('{key}','{status}',{pending}) "
                     f"ON DUPLICATE KEY UPDATE state='{status}',pending={pending};")
        for row in r.get('exceptions',[]):
            order = row['order']
            if not re.fullmatch('OD[0-9]{3}', order):
                raise ValueError('非法模拟订单')
            issue = 'late' if row['issue']==LATE else 'missing_tracking'
            lines.append(f"INSERT INTO exception_history VALUES ('{key}','{order}','{issue}') "
                         f"ON DUPLICATE KEY UPDATE issue='{issue}';")
    return '\n'.join(lines+['COMMIT;', ''])


def main():
    cli=argparse.ArgumentParser()
    task=cli.add_mutually_exclusive_group(required=True)
    task.add_argument('--serve',action='store_true')
    task.add_argument('--mysql',action='store_true')
    task.add_argument('--daily',type=Path)
    cli.add_argument('--port',type=int,default=8765)
    args=cli.parse_args()
    root=ROOT/'outputs'
    if args.serve:
        with server(root,args.port) as http:
            print('http://127.0.0.1:%d/summary'%http.server_port,flush=True)
            http.serve_forever()
    elif args.mysql:
        root.mkdir(exist_ok=True)
        file=root/'history-import.sql'
        file.write_text(mysql_export(root),encoding='utf8')
        print(file)
    else:
        print(daily(snapshot(args.daily)))


if __name__=='__main__':
    main()
