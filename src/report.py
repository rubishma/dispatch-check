from html import escape


def render(out, counts, ledger):
    steps = ['01-首次核对','02-原样复跑','03-仓库补单']
    cards = ''
    for i, (step,c) in enumerate(zip(steps,counts)):
        note = ['新增 6 条，等待跟进','新增 0 条，保留备注','解除 1 条，保留历史'][i]
        cards += f'<article><small>{step.replace("-", "　")}</small><h2>{c["未解除"]} <span>单待跟进</span></h2>{note}<p><a href="{step}/跟进台账.csv">下载台账 ↓</a></p></article>'
    rows = ''
    for k, r in ledger.items():
        cls = 'done' if r['核对结果']=='已解除' else ''
        rows += f'<tr class="{cls}">' + ''.join('<td>'+escape(r[x] or '—')+'</td>' for x in
            ['订单号','异常类型','截止时间','核对结果','负责人','备注']) + '</tr>'
    page = """<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>发货核对 · 演示报告</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f7;color:#132e40;font:15px/1.6 "Microsoft YaHei",sans-serif}main{max-width:1020px;margin:auto;padding:4vw 20px}
header,section{display:flex;gap:16px;align-items:center}header{justify-content:space-between;border-bottom:1px solid #ccd6de;padding-bottom:14px}
b,a,.done{color:#00776e}b{letter-spacing:2px}small,span,footer{color:#526781}article,aside{background:white;border:1px solid #d9e1e7;border-radius:14px;padding:20px;flex:1}article:last-child{background:#103748;color:white}article:last-child *{color:#a2eee1}
h1{margin:24px 0 4px}h2{font: bold 40px Arial;margin:10px 0}span{font-size:15px}p{margin:6px 0 18px}article p{margin:14px 0 0}aside{margin:20px 0;overflow:auto}table{border-collapse:collapse;width:100%;white-space:nowrap}th,td{text-align:left;border-bottom:1px solid #edf0f4;padding:10px}th{background:#f3f6f8}footer{font-size:13px}@media(max-width:660px){section{display:block}article{margin-bottom:8px}h1{font-size:24px}}
</style><main><header><b>DISPATCH / 发货核对</b><small>模拟数据 · 本地运行</small></header>
<h1>30 笔订单，哪些还需要跟进？</h1><p>2026-12-12 12:00 北京时间　·　首次发现 4 单超时未见出库，2 单缺运单号。OD004 刚到截止时间，暂不催仓。</p>
<section>""" + cards + """</section><aside><h3>补单后 · 历史台账</h3><p>OD002 已补录有效运单号，核对结果更新，人工备注保留。</p>
<table><tr><th>订单号</th><th>原异常</th><th>截止时间</th><th>核对结果</th><th>负责人</th><th>备注</th></tr>""" + rows + """</table></aside>
<footer>未见出库记录需向仓库核实。此报告来自固定样例，仅演示本地台账，未连接真实店铺或飞书。</footer></main></html>"""
    (out/'核对报告.html').write_text(page, encoding='utf8')
