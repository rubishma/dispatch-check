# 发货异常核对助手

[在线体验三轮核对](https://rubishma.github.io/dispatch-check/) · [下载项目](https://github.com/rubishma/dispatch-check/archive/refs/heads/main.zip)

**个人模拟项目 · Python 3.9+ · Windows · 无第三方依赖**

订单和出库表每天都变，跟单员昨天的备注还能不能保留？双击 **run.cmd**，程序用同一批模拟订单跑三轮，在浏览器打开结果。每次保存到独立目录，不改原表，不发送数据。

**订单表 + 出库表 → 按订单号核对 → 异常跟进台账**

[观看 72 秒演示](docs/demo.mp4) · [三轮实测记录](docs/实测记录.md) · [操作说明](docs/SOP.md)

视频使用影刀客户端实测画面、三轮本地台账和飞书 API 回读日志。下载后可离线观看，无需登录飞书。

![三次运行的真实本地报告](docs/report.png)

[GitHub Releases](https://github.com/rubishma/dispatch-check/releases) · [历史、API 与 MySQL](docs/history.md) · [补单日报样例](docs/evidence/daily.md) · [日报 Skill](skills/dispatch-daily/SKILL.md)

## 处理流程

```text
店铺订单 ─┐                     ┌─ 有出库记录 ── 无运单号 → 补号
          ├─ 校验 → 匹配订单号 ─┤               有运单号 → 通过或解除
仓库出库 ─┘                     └─ 无出库记录 ── 超过截止 → 催仓核实
                                                 未超过 → 暂缓
```

| 固定时点演示 | 新增 | 未解除 | 历史 |
| --- | ---: | ---: | ---: |
| 核对 30 笔订单与 25 条出库记录 | 6 | 6 | 6 |
| 模拟小林给 OD002 填写备注后重跑 | 0 | 6 | 6 |
| 仓库补入 OD002 的运单号 | 0 | 5 | 6 |

**面试演示**　先看 OD004 的截止时间，解释为什么正好 12 点不催仓。再对比第二、三份台账中 OD002 的核对结果与备注。最后展示缺列拒绝整批的测试，说明怎样避免把导出错误当成仓库漏发。

- [操作和排错](docs/SOP.md) · [人工核对清单](samples/expected.md) · [飞书测试表配置](docs/feishu.md)
- [核心逻辑](src/check.py) · [自动测试](tests/test_check.py) · [独立 SQL 练习](sql/practice.sql)
- 在仓库根目录执行 `python -m unittest discover -s tests -v`。测试使用临时目录和模拟客户端，无需网络。
- [影刀六节点实拍](docs/flow0.jpg) · [搭建步骤](docs/影刀流程.md)。配置错误时先记录原因，再抛出异常，修正后可重新运行。
- 本地、MySQL、[影刀客户端](docs/影刀流程.md)和[飞书接口](docs/feishu.md)均已分别实测。查看[实测记录与日志](docs/实测记录.md)。影刀可选打开[本批飞书预览](docs/影刀流程.md)，有变更时需确认后才写入。见[同批实测日志](docs/evidence/batch-preview.txt)。

只支持单店铺、单包裹、顺序运行。无出库记录只代表待核实，无法证明仓库漏发。演示未使用真实客户数据或衡量实际节省工时。
