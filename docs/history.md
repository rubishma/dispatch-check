# 批次历史、日报与查询接口

仅处理此项目的模拟导出目录。运行环境为 Windows 与 Python 3.9+，不依赖数据库或在线模型。

## 生成日报

在仓库根目录运行 `python src/robot.py`，本机会通过临时 HTTP 导出页下载两张表。此方式在流程日志标为 offline，影刀实跑为 yingdao。按输出路径打开「异常日报.md」。双击 run.cmd 只演示三轮台账，不创建 rpa 批次。

如需重新核对，在命令行执行 `python src/history.py --daily "outputs/rpa-实际批次名"`。文件被修改或校验失败时中止。日报按本批下载数据生成，不能证明飞书写入成功。[实测补单日报](evidence/daily.md)

[日报 Skill](../skills/dispatch-daily/SKILL.md) 供 Codex 读取使用，可要求它按指定批次核对统计摘要和异常明细，再撰写日报。项目不会自动安装 Skill、请求大模型或发送消息。

## 本机接口

执行 `python src/history.py --serve`，在浏览器打开 http://127.0.0.1:8765/summary 。可加 --port 8766 换端口。按 Ctrl+C 停止。服务仅监听本机，仅返回模拟订单号、批次和统计信息。

| GET | 结果 |
| --- | --- |
| /health | 服务状态 |
| /runs | 按开始时间倒序列出成功、失败或校验异常的批次 |
| /summary | 最新批次的订单、出库、通过和异常数量 |
| /exceptions | 最新批次待催仓、待补号的模拟订单 |

没有可用的最新批次时，后两个接口返回 409。先查 /runs 和对应流程日志，避免把上一批数据当成本次结果。未知路径返回 404。只有含 batch.json 或 failed.json 的新格式目录进入历史。

## MySQL 8 可选留档

运行 `python src/history.py --mysql`，检查生成的 outputs/history-import.sql。该命令只导出文件。用 MySQL 客户端选择独立的模拟数据库后导入，不要使用已有业务库。run_history 以批次号为主键，exception_history 以批次号和订单号为联合主键。保留各批次当时的待办快照，重复导入同批不会增加行数。

~~~sql
SELECT run_id, state, pending FROM run_history ORDER BY run_id DESC;
SELECT e.run_id, e.issue, COUNT(*) AS total
FROM exception_history e JOIN run_history r ON e.run_id = r.run_id
WHERE r.state = 'ok' GROUP BY e.run_id, e.issue;
~~~

查询接口读取本地文件，MySQL 是可选的留档副本。
