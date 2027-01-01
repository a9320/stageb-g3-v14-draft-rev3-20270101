# 环境事件 E · rp_filter 第三次漂移（只读观测，未恢复）· 2027-01-01 22:28

- 观测：v1.4 预检只读沙箱干跑 #4（22:28:26，OUT=/tmp，非 S06）→ `核验4 FAIL: rp_filter_all_eth0=20(exp 00)`（all=2, eth0=0）；`核验4b WSL_LIST_UNAVAILABLE`（发行版内 wsl.exe 不可用）；`keepalive remain=10357 < 10920` FAIL；`核验1` FAIL（Windows 身份文件未写，预期）。
- 时间窗：干跑 #3（21:53:59）时 rp_filter 0/0、核验4 PASS、4b PASS、keepalive PASS（remain 12429）；干跑 #4（22:28:26）已漂移 → 漂移发生在 21:54–22:28。
- 旁证（只读）：`D:\WSL\Ubuntu-24.04\ext4.vhdx` mtime **2027-01-01 21:56:11**（表示 Ubuntu-24.04 约 21:56:11 被启动/写入）；22:29:11 Windows 侧 `wsl.exe -l -v`：Ubuntu-24.04 Stopped、docker-desktop Stopped、bench-pilot Running。启动来源按证据 **UNKNOWN**（vhdx mtime 不能证明启动者）。
- 其余隔离项 22:29:11：rule100=1、table100_default=1、main_default=0、IPv6 仅 fe80::/64、代理 1442 监听 127.0.0.1:18080、dockerd 1000。
- ZCode 自事件 D 以来 WSL 调用：事件 D 解析器测试（21:44）、干跑 #1/#2/#3/#4（21:51–22:28）、只读状态采集（22:28:43 / 22:29:11），全部 `wsl.exe -d bench-pilot-disposable -e bash -c`；无 Ubuntu-24.04 启动命令、无其他 wsl 调用。
- 处置：**未执行隔离恢复脚本**（六-A / 事件 C / 事件 D 一次性授权均已消耗；再次恢复须新的单独授权）；未改任何状态；S06 保持停止（即便无漂移，keepalive remain 已 < 10920 s → precheck 亦 `BLOCKED_ENV`）。
- 待：用户/GPT 裁定是否需要新的隔离恢复授权（以及是否另行批准新 keepalive）；在此之前 S06 不执行。
