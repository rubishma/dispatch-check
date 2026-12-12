# 飞书专用测试表 · 三轮接口实测通过

[实测记录](实测记录.md)中的专用表已完成补单，勿用旧样例重跑。以下从空表开始的步骤仅适用于新的独立测试表。默认 run.cmd 不调用网络。使用前需确认测试表可见全部记录，并禁止并发执行或其他自动化同时写入。

1. 创建独立的空白多维表格，允许飞书生成的全空占位行，含备注等内容却无订单号时会中止。以下八列全部选择文本，首列为订单号。

   订单号、异常类型、截止时间、核对结果、首次发现时间、负责人、跟进状态、备注。

2. 建立“待催仓”和“待补单号”视图，各自筛选对应异常类型及核对结果为未解除。“已解除”只看已解除记录。应用选择租户权限 base:field:read、base:record:retrieve、base:record:create 和 base:record:update，文档只给测试应用可编辑权限，访客只读。用不同身份实测权限，筛选不代表权限。
3. 在本机当前进程配置 FS_APP_ID、FS_APP_SECRET、FS_BASE（app_token）、FS_TABLE（table_id）。不写入代码、录屏或聊天。空表首次运行前，人工确认应用可读取所有行，再临时设置 FS_ALLOW_EMPTY 为 YES。首次写入后移除此变量。
4. `python src/feishu.py` 预览。确认目标和预计新增 6 条，再用 `python src/feishu.py --apply` 写入。给 OD002 填写负责人、状态、备注，复跑预览应变更 0 条。
5. `python src/feishu.py --fixed` 预览应更新 1 条，确认后加 --apply。此后继续用 --fixed，避免以旧样例重新打开异常。检查人工字段、历史数、三个视图和只读权限。
6. 超时可能已经写入。停止操作，检查 outputs 下的 sync 日志和飞书原表，等待记录可查后重新预览，逐条确认。部分可见、权限不明、重复记录或数量异常时禁止继续写入。

[飞书接口示例](https://open.feishu.cn/document/agile-project-cycle-management-based-on-bitable/introduction) · [权限及常见问题](https://open.feishu.cn/document/docs/bitable-v1/faq?lang=zh-CN)

## 联调与回读

双击 feishu-preview.cmd 可临时输入四项参数，仅预览。若表完全为空，确认完整可见后在当前进程设置 FS_ALLOW_EMPTY。程序先核对 8 个文本字段，再按订单号匹配非空记录。只要任意字段有内容就必须有合法订单号。写入后最多回读三次，字段值或人工备注不一致时中止。先检查同步日志和原表，不能直接重跑新增。

公开版不含私人测试表配置。请使用自己的模拟表，避免将凭据写入仓库。
