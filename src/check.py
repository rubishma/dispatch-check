"""单店铺、串行运行的订单核对工具。"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'samples'
AT = '2026-12-12 12:00'
FMT = '%Y-%m-%d %H:%M'
KEY, DUE, WAY = '订单号', '承诺发货截止时间', '运单号'
LATE, EMPTY, OK, WAIT = '待催仓', '待补单号', '核对通过', '尚未超时'
FIELDS = [KEY, '异常类型', '截止时间', '核对结果', '首次发现时间', '负责人', '跟进状态', '备注']


def read(path, columns):
    data = {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, strict=True)
        names = reader.fieldnames or []
        missing = set(columns) - set(names)
        if missing or len(set(names)) != len(names):
            raise ValueError(f'{path.name} 表头重复或缺列 {" ".join(sorted(missing))}')
        for row in reader:
            where = f'{path.name} 第{reader.line_num}行'
            if None in row or None in row.values():
                raise ValueError(where + ' 列数不符')
            k = row[KEY].strip()
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', k) or k in data:
                raise ValueError(where + ' 订单号为空、非法或重复 ' + k)
            row[KEY] = k
            if DUE in columns:
                try:
                    datetime.strptime(row[DUE], FMT)
                except ValueError:
                    raise ValueError(where + ' 日期格式错误，请用 YYYY-MM-DD HH:MM')
            if WAY in columns:
                row[WAY] = row[WAY].strip()
            data[k] = row
    if not data and columns != FIELDS:
        raise ValueError(path.name + ' 无数据，请核实导出是否完整')
    return data


def classify(orders, warehouse, at):
    now = datetime.strptime(at, FMT)
    extra = warehouse.keys() - orders.keys()
    if extra:
        raise ValueError('出库表有未知订单 ' + ', '.join(sorted(extra)))
    result = {}
    for k, row in orders.items():
        if k in warehouse:
            result[k] = OK if warehouse[k][WAY] else EMPTY
        else:
            result[k] = LATE if now > datetime.strptime(row[DUE], FMT) else WAIT
    return result


def reconcile(orders, result, old, at):
    ledger = {k: dict(v) for k, v in old.items()}
    for k, state in result.items():
        if state in (LATE, EMPTY):
            record = ledger.setdefault(k, dict(zip(FIELDS, [k, '', '', '', at, '', '待跟进', ''])))
            record.update(异常类型=state, 截止时间=orders[k][DUE], 核对结果='未解除')
        elif state == OK and k in ledger:
            ledger[k]['核对结果'] = '已解除'
    return ledger


def save(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "'" + v if v.lstrip().startswith(('=', '+', '-', '@')) else v
                             for k, v in row.items()})


def run(folder, orders_path, wh_path, at, ledger_path=None):
    folder.mkdir(parents=True, exist_ok=False)
    orders = read(orders_path, [KEY, DUE])
    wh = read(wh_path, [KEY, WAY])
    result = classify(orders, wh, at)
    old = read(ledger_path, FIELDS) if ledger_path else {}
    table = reconcile(orders, result, old, at)
    counts = {s: list(result.values()).count(s) for s in (OK, LATE, EMPTY, WAIT)}
    counts.update(订单=len(orders), 出库=len(wh), 新增=len(table)-len(old),
                  更新=sum(table[k] != old[k] for k in old),
                  未解除=sum(r['核对结果']=='未解除' for r in table.values()), 历史=len(table))
    save(folder/'异常明细.csv', [table[k] for k, s in result.items() if s in (LATE, EMPTY)])
    save(folder/'跟进台账.csv', table.values())
    log = f'核对时点 {at} 北京时间\n' + json.dumps(counts, ensure_ascii=False, indent=2)
    (folder/'统计摘要.txt').write_text(log, encoding='utf-8-sig')
    (folder/'运行.log').write_text(f'{orders_path.name} + {wh_path.name}\n{log}\n本地核对成功', encoding='utf8')
    print(folder.name, ' | '.join(f'{k} {v}' for k,v in counts.items()))
    return counts, table


def demo(out):
    a, b, c = [out/name for name in ('01-首次核对','02-原样复跑','03-仓库补单')]
    orders, wh = SAMPLE/'orders.csv', SAMPLE/'warehouse.csv'
    first, table = run(a, orders, wh, AT)
    table['OD002'].update(负责人='小林', 备注='已联系仓库', 跟进状态='跟进中')
    save(a/'人工跟进后.csv', table.values())
    second, _ = run(b, orders, wh, AT, a/'人工跟进后.csv')
    third, final = run(c, orders, SAMPLE/'fixed.csv', AT, b/'跟进台账.csv')
    from report import render
    render(out, [first,second,third], final)


def main():
    parser = argparse.ArgumentParser(description='发货异常核对（默认模拟演示）')
    parser.add_argument('--input', type=Path, help='含 orders.csv 和 warehouse.csv 的目录')
    parser.add_argument('--ledger', type=Path, help='上一批人工维护后的跟进台账')
    parser.add_argument('--at', help='北京时间 YYYY-MM-DD HH:MM')
    parser.add_argument('--open', action='store_true')
    args = parser.parse_args()
    now = datetime.now(timezone(timedelta(hours=8)))
    out = ROOT/'outputs'/now.strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    try:
        if args.input:
            run(out/'本地核对', args.input/'orders.csv', args.input/'warehouse.csv',
                args.at or now.strftime(FMT), args.ledger)
        elif args.ledger or args.at:
            parser.error('请配合 --input 使用')
        else:
            demo(out)
        print('结果位置', out)
        if args.open:
            import os
            os.startfile(str(out if args.input else out/'核对报告.html'))
    except (ValueError, OSError, csv.Error) as exc:
        (out/'失败.log').write_text(str(exc), encoding='utf8')
        print('运行失败', exc, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
