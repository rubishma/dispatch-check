# 发货异常核对助手

**[逐单查看三轮核对](https://rubishma.github.io/dispatch-check/#case)　·　[看 72 秒实测演示](https://rubishma.github.io/dispatch-check/#demo)　·　[返回作品集](https://github.com/rubishma)**

仓库说已经发货，店铺里却没有运单号。跟单员要先看出库表，才能判断该催仓还是补号。我用 Python 按订单号对照两张表，把需要跟进的订单列到台账里，下一次核对时保留之前的备注。

**30 笔模拟订单，首次核对发现 4 笔需催仓、2 笔缺运单号。** 仓库补录 OD002 后，飞书只更新这一条，跟单员写的“已联系仓库”仍然保留。

| 同一批订单 | 出库记录 | 待催仓 | 待补号 | 飞书新增 / 更新 | 未解除 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [首次核对](docs/data/round-1.csv) | 25 | 4 | 2 | 6 / 0 | 6 |
| [小林填写备注后用原表重跑](docs/data/round-2.csv) | 25 | 4 | 2 | 0 / 0 | 6 |
| [仓库补录 OD002 的出库和运单号](docs/data/round-3.csv) | 26 | 3 | 2 | 0 / 1 | 5 |

[飞书接口回读日志](docs/evidence/feishu.txt) · [本地报告](docs/report.png) · [订单与出库样例](samples/) · [人工核对清单](samples/expected.md)

## 哪些订单需要跟进？

- **OD002 查不到出库记录。** 发货截止时间是 10:00，核对时已到 12:00，联系仓库核实。仅凭缺少记录，无法断定仓库漏发。
- **OD003 已登记出库。** 运单号一栏为空，提醒补号。
- **OD004 刚到截止时间。** 虽然出库表里也没有这笔订单，但还没超时，暂缓催仓。

![飞书测试看板，五笔未解除，一笔已解除，保留全部六条历史](docs/dash0.jpg)

补单后，OD002 的核对结果变为“已解除”，人工跟进状态仍为“跟进中”。看板把历史类型、核对结果和人工状态分开统计。当天剩余的 5 笔待办可直接查看[补单日报](docs/evidence/daily.md)。

## 五次迭代

| 变更记录 | 解决的问题 |
| --- | --- |
| [#1 修正同步判断](https://github.com/rubishma/dispatch-check/pull/1) | 阻止旧批次重新打开已解除的异常。飞书只读到部分数据或写入超时时，先核实结果。 |
| [#2 衔接影刀与飞书预览](https://github.com/rubishma/dispatch-check/pull/2) | 选用影刀刚下载的文件。预览后文件或远端记录有变动，需要重新核对。[同批预览日志](docs/evidence/batch-preview.txt) |
| [#3 增加飞书看板](https://github.com/rubishma/dispatch-check/pull/3) | 将历史催仓 4 笔与当前待催仓 3 笔区分开，保留跟单员备注。[看板实拍](docs/dash0.jpg) |
| [#4 增加批次查询与日报](https://github.com/rubishma/dispatch-check/pull/4) | 本机验证 4 个 HTTP 查询接口。同一批次两次导入 MySQL，运行记录仍为 1 条。[复现步骤](docs/history.md) |
| [#5 在下载前检查配置](https://github.com/rubishma/dispatch-check/pull/5) | 影刀开关误填成文本，程序在下载前报错并停止。修正配置后重跑，生成 5 笔待办的日报。[流程截图](docs/flow0.jpg) · [实测记录](docs/实测记录.md) |

## 本机复现

Windows 安装 Python 3.9 或更高版本后，[下载源码](https://github.com/rubishma/dispatch-check/archive/refs/heads/main.zip)并解压，双击 `run.cmd`。浏览器会打开本地结果。默认演示使用模拟订单，不改原表，不对外发送数据，无需额外 Python 库。

在仓库根目录运行 `python -m unittest discover -s tests -v`，可离线检查缺列、重复处理等情况。

- [操作与排错](docs/SOP.md) · [核心代码](src/check.py) · [自动测试](tests/test_check.py) · [发布版本](https://github.com/rubishma/dispatch-check/releases)
- [影刀搭建](docs/影刀流程.md) · [主流程日志](docs/evidence/yingdao-main.txt) · [飞书测试表配置](docs/feishu.md) · [字幕视频](docs/demo.mp4)
- [本机查询接口与 MySQL](docs/history.md) · [日报 Skill](skills/dispatch-daily/SKILL.md) · [独立 SQL 练习](sql/practice.sql)

**实测范围**　个人项目，使用单店铺、每单一个包裹的模拟数据，按批次顺序运行。影刀从本机模拟导出页下载文件，飞书三轮读写在测试表中单独验证。另一次同批预览时远端已有补单结果，未再次写入。未使用客户订单，未测算生产环境节省的工时。
