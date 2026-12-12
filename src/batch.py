"""Two ordered, immutable simulation snapshots. Consume the exact exported bytes."""
from pathlib import Path
import hashlib
import json
from check import SAMPLE, read, KEY, DUE, WAY

FILES = ('orders.csv', 'warehouse.csv')


def validate(folder, fixed):
    hashes = {}
    for name in FILES:
        source = 'fixed.csv' if fixed and name == FILES[1] else name
        path = folder/name
        if not path.is_file() or path.read_bytes() != (SAMPLE/source).read_bytes():
            raise ValueError('缺表或内容与本批不符 '+name)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def seal(out, fixed, hashes):
    info = {'batch': out.name, 'version': 2 if fixed else 1, 'files': hashes}
    (out/'batch.json').write_text(json.dumps(info, indent=2), encoding='utf8')


def load(out):
    out = Path(out)
    info = json.loads((out/'batch.json').read_text(encoding='utf8'))
    if info['batch'] != out.name or info['version'] not in (1, 2):
        raise ValueError('批次标识错误')
    fixed = info['version'] == 2
    folder = out/'downloads'
    if info['files'] != validate(folder, fixed):
        raise ValueError('批次摘要不符')
    orders = read(folder/FILES[0], [KEY,DUE])
    warehouse = read(folder/FILES[1], [KEY,WAY])
    if info['files'] != validate(folder, fixed):
        raise ValueError('文件已变化')
    return orders, warehouse, fixed, digest(info)
