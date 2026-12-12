"""影刀调用入口和仅绑定本机的模拟导出页。"""
import os
import batch
import history
import json
import subprocess
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.request import urlopen, build_opener, ProxyHandler
from contextlib import contextmanager
from check import SAMPLE, ROOT, AT, run

FILES = batch.FILES
PAGE = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>仓库与店铺 · 报表导出</title>
<style>body{font:17px/1.7 "Microsoft YaHei";background:#edf3f6;color:#173545;margin:8% auto;width:80%;max-width:760px}
main{background:white;border-radius:18px;padding:32px}b{color:#00776e}
a{display:block;margin-top:18px;border:1px solid #b6d5d7;padding:18px;color:#12656c;text-decoration:none;border-radius:10px}
a:hover{background:#e2f8f2}span{float:right}</style>
<main><b>DISPATCH / 模拟业务后台</b><h1>发货核对 · 导出中心</h1>
快照时间　2026-12-12 12:00　 北京时间
<a id="orders" href="/orders.csv"><span>导出 CSV ↓</span>店铺订单　30 笔</a>
<a id="warehouse" href="/warehouse.csv"><span>导出 CSV ↓</span>仓库出库　COUNT 笔</a>
<p>仅含模拟数据。两张表下载完成后才会核对。</p></main></html>"""


@contextmanager
def portal(fixed=False):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == '/':
                content = PAGE.replace('COUNT','26' if fixed else '25').encode()
                mime = 'text/html'
            elif self.path in ('/orders.csv','/warehouse.csv'):
                name = self.path[1:]
                src = 'fixed.csv' if fixed and name == FILES[1] else name
                content = (SAMPLE/src).read_bytes()
                mime = 'text/csv'
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type', mime+'; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            if mime=='text/csv':
                self.send_header('Content-Disposition','attachment; filename="'+name+'"')
            self.send_header('Content-Length',str(len(content)))
            self.end_headers()
            self.wfile.write(content)

    with HTTPServer(('127.0.0.1',0),Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield 'http://127.0.0.1:%d/' % server.server_port
        finally:
            server.shutdown()
            thread.join()


def yingdao(url, folder):
    import xbot
    browser = xbot.web.create(url, mode='cef')
    try:
        for name in FILES:
            link = browser.find_by_xpath("//a[@id='%s']" % name.split('.')[0],timeout=10)
            link.download(str(folder), file_name=name, overwrite=False,
                          wait_complete=True, wait_complete_timeout=30)
    finally:
        browser.close()


def offline(url, folder):
    """本机联测替身，不计为影刀实跑。"""
    client = build_opener(ProxyHandler({}))
    for name in FILES:
        with client.open(url+name,timeout=5) as r:
            (folder/name).write_bytes(r.read())


def execute(download=yingdao, fixed=False, base=None, previous=None):
    out = (base or ROOT/'outputs')/datetime.now().strftime('rpa-%Y%m%d-%H%M%S-%f')
    folder = out/'downloads'
    folder.mkdir(parents=True)
    log = out/'流程.log'
    log.write_text('下载方式 '+download.__name__+'\n',encoding='utf8')
    try:
        with portal(fixed) as url:
            download(url, folder)
        hashes = batch.validate(folder, fixed)
        counts,_ = run(out/'核对结果',folder/FILES[0],folder/FILES[1],AT,previous)
        batch.seal(out, fixed, hashes)
        (out/'异常日报.md').write_text(history.daily(history.snapshot(out)), encoding='utf8')
        with log.open('a',encoding='utf8') as f:
            print('两表验证通过',counts,file=f)
        return out
    except Exception as exc:
        (out/'failed.json').write_text(json.dumps({'error':type(exc).__name__}),encoding='utf8')
        with log.open('a',encoding='utf8') as f:
            print('已中止',type(exc).__name__,str(exc),file=f)
        raise


def main(args):
    settings = ROOT/'work'/'flow.local'
    opts = json.loads(settings.read_text(encoding='utf8')) if settings.exists() else {}
    if not isinstance(opts, dict) or any(
        key in opts and not isinstance(opts[key], bool) for key in ('fixed', 'preview')
    ):
        raise ValueError('批次配置错误，flow.local 应为 JSON 对象，fixed 和 preview 只能填 true 或 false')
    fixed = opts.get('fixed') is True
    previous = ROOT/'docs'/'data'/'round-2.csv' if fixed else None
    out = execute(fixed=fixed, previous=previous)
    os.startfile(str(out/'核对结果'))
    if opts.get('preview') is True:
        subprocess.Popen(['pythonw.exe', str(ROOT/'src'/'review.py'), str(out)], cwd=ROOT)
    return str(out)


if __name__ == '__main__':
    print(execute(offline))
