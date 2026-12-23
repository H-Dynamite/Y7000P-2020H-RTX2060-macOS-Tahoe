# HDMI 无信号和热重启卡住，分别怎么查

[返回首页](../README.md)

## 外屏进桌面后才插，显示器一直提示无信号

先看内屏是否正常，再确认显示器选对 HDMI 输入。保留一条已经用其他设备验证过的线。记录显示器是开机前就接着，还是桌面出现后第一次接入。两种情况会走不同的驱动路径。

在终端执行以下命令，仅读取最近 10 分钟的相关日志。没有匹配结果也可能是日志已过期，或当前登录用户看不到内核记录。

```sh
/usr/bin/log show --last 10m --style compact --info --predicate \
  'process == "kernel" AND (eventMessage CONTAINS[c] "NVRM" OR eventMessage CONTAINS[c] "RmInitAdapter")' |
  grep -Ei 'first-hdmi|RmInitAdapter|connected [01]|0x400|applyModeSetConfig|boot guard'
```

| 观察到的现象 | 如何判断 |
| --- | --- |
| 一直没有 `RmInitAdapter succeeded` | 先确认 NVIDIA 主驱动是否完成初始化。外屏补丁要等主驱动就绪。 |
| 拔线启动后没有 `first-hdmi: reserved offline fb0` | 确认是否用了实验版模块和实验参数，并逐项检查显卡、控制台和端口条件。 |
| 插线后仍是 `connected 0` 或 EDID 长度为零 | 驱动尚未读到完整的显示器信息。检查线缆、输入源及端口映射。 |
| 已读到 EDID，出现 `no validated 1080p60 mode` | 当前时序不满足补丁的首选条件。不要直接把别人的 EDID 写进本机。 |
| 出现 `modeset refused` | 驱动拒绝了这次模式切换。保留前后的错误码，停止反复插拔。 |
| 出现 `0x400 online` 但外屏仍黑 | 检查“系统设置 → 显示器”有没有第二台显示器，再与外屏实际画面对照。只有日志不能算通过。 |
| 已接线启动，直接出现 `connected 1` 和模式设置成功 | 这是已连接的启动路径，通常看不到预留离线接口的日志。 |

本机曾在重新启动 WindowServer 后恢复外屏。这会结束图形会话，可能丢失未保存的工作。不要把它作为自动修复步骤。

## 点了重新启动，卡在苹果标志或启动文字

本机在改动 HDMI 模块之前就偶尔遇到该问题，拔掉 HDMI 也能复现。记录这些信息比猜最后一行驱动名更有用。

1. 写下点重启的时间、HDMI 是否接着、是否看到了 OpenCore 菜单，以及屏幕停了多久。
2. 如果没有明确报错，给显卡留出初始化时间。本机配置了 `nvrmsettle=15000`。拍下停住前几秒的滚屏文字和最终画面，先不要反复强制重启。
3. 恢复启动后执行下面的只读查询，查看时间线上有几次引导。分别核对引导器、内核和桌面阶段。

```sh
last -10 reboot shutdown
sysctl -n kern.boottime
tail -n 5 /Library/NullMoth/bootguard.log
find /Library/Logs/DiagnosticReports -maxdepth 2 \
  \( -name '*.panic' -o -name '*panic*.ips' -o -name '*.shutdownStall' \) -print
```

| 本机采集的记录 | 卡住后强制开机 | 另一次正常重启 |
| --- | --- | --- |
| OpenCore 启动记录 | 两次，相隔约 63 秒 | 一次 |
| macOS 内核日志 | 只找到第二次的启动记录 | 有连续启动记录 |
| 关机阶段 | 有 shutdownStall 采样 | 同样有 shutdownStall 采样 |
| NVIDIA 初始化 | 只确认强制开机后成功 | 成功，启动时已识别到外屏 |

正常启动也出现过 NVMe 控制器初始化、AHCI 端口复位和 HDAS 相关提示。仅凭最后一行文字或一份关机采样，无法定位故障。历史上另有两份 panic 在 NVRM 初始化分配锁时检测到内存损坏，检测位置并不能证明由哪个组件写坏内存。此次热重启卡住没有留下同样的 panic。

### 调试记录

本机的 OpenCore 在 `Misc → Debug` 下使用 `Target=67`，后来打开了 `AppleDebug` 和 `ApplePanic`。前者把 boot.efi 调试信息写入引导日志，后者尝试在引导分区保存内核崩溃信息。硬卡死有可能没有 panic。开启后曾正常重启一次，不能判定问题已修复。[OpenCore 参数说明](https://github.com/acidanthera/OpenCorePkg/blob/master/Docs/Configuration.tex#L3594-L3619)

如果要做显卡对照测试，只在独立的诊断引导副本中单独测试 `-nvrmnogo`，它会推迟 NVIDIA 自动初始化。仅在已验证核显能独立显示、恢复路径可用时进行，期间可能没有 HDMI 和独显加速。本机尚未完成该对照。[驱动参数说明](https://github.com/nullmoth/nvidia-macos-driver/blob/f2ca179bedcfb96eeff35aec2947648a434850c2/README.md#L102-L111)

**反馈时请只贴必要片段。** 先去掉用户名、主机名、磁盘标识、序列号、MLB、ROM、网络地址和密钥。不要上传原始 EFI、SysReport、完整崩溃报告或 NVRAM 转储。
