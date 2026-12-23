# 首次插入 HDMI 的 NVRMFB 补丁 · r1

[首页](../README.md) · [配置与恢复](efi.md) · [排查日志](troubleshooting.md)

## 先确认端口

本机 Intel 核显负责内屏。拔线进入桌面再接 HDMI 曾读到显示器信息，但系统只列出内屏。测试前从自己的驱动日志核对端口，尤其是 `0x400`、连接器 `0x3`。标识可能随机型和走线变化。

- 本补丁只处理 Darwin 25、PCI `10DE:1F15`、第 0 个帧缓冲。要求 `nvfb=1`、`gfxrst=4` 和实验开关 `nvfbfirst=0x400`。
- 启动枚举必须确认 NVIDIA 无已连接显示器且 0x400 处于断开状态。还要找到 Intel 显示设备，确认控制台不在 NVIDIA 显存映射内，且未开启环绕显示或核显代理。
- 驱动为离线帧缓冲预留约 8 MiB，不伪造 EDID。首次接入核对 HDMI 类型、EDID 长度与校验和、可用显示通道和驱动支持的逐行 1920 × 1080、59–61 Hz 模式。
- 一个连接周期最多尝试三次，确认断开后重置。测试和提交模式都成功，才向系统发送连接通知。后续拔插沿用原版逻辑。已接外屏开机时仍走原来的已连接路径。

本机一次已接线启动也成功显示，但这不代表补丁修复了热重启卡住。多屏、扩展坞、其他接口映射和只有高刷新率时序的屏幕均未验证。

## 构建与测试

在装有 macOS SDK、Clang、Git 和 Python 3 的 Mac 上打开终端，进入本仓库根目录。使用新的工作目录，避免改动其他源码。以下命令只构建文件，不写 EFI，不加载驱动。网络下载失败或任一步检查不通过就停止。

```bash
set -e
GUIDE="$PWD"
WORK="$(mktemp -d)"
PIN=f2ca179bedcfb96eeff35aec2947648a434850c2
git clone --depth 1 --branch v3.4.1 https://github.com/nullmoth/nvidia-macos-driver.git "$WORK/driver"
git clone --depth 1 --branch 620.70.06 https://github.com/NVIDIA/open-gpu-kernel-modules.git "$WORK/ogkm"
cd "$WORK/driver"
test "$(git rev-parse HEAD)" = "$PIN"
git apply --check --whitespace=error "$GUIDE/patches/first-hdmi.patch"
git apply "$GUIDE/patches/first-hdmi.patch"
git diff --check
python3 "$GUIDE/tools/test_first_hdmi.py" .
```

在同一终端继续。NVRMFB 编译需要匹配的 NVKMS 接口。以下步骤只取上游颜色范围补丁中针对 `nvkms-kapi.h` 的部分，对应固定版本的目录布局。

```bash
export OGKM="$WORK/ogkm"
sed -n '/^--- a\/kapi\/interface\/nvkms-kapi\.h$/,$p' \
  kexts/NVRM/patches/620-color-range.patch > "$WORK/kapi-header.patch"
test -s "$WORK/kapi-header.patch"
(cd "$OGKM/src/nvidia-modeset" && patch -p1 -F0 < "$WORK/kapi-header.patch")
bash build/fb_build.sh kexts "$WORK/out"
FB="$WORK/out/NVRMFB.kext"
P="$FB/Contents/Info.plist"
plutil -replace CFBundleVersion -string 3.4.1 "$P"
plutil -replace CFBundleShortVersionString -string 3.4.1 "$P"
plutil -insert FirstHDMIBuild -string experimental-r1 "$P"
plutil -lint "$P"
file "$FB/Contents/MacOS/NVRMFB"
printf '输出目录 %s\n' "$WORK/out"
```

上游测试在同一份已应用补丁的代码中运行。补丁为其中一个模拟对象补上离线状态字段，保留原断言。

```bash
for suite in fb_boot_retry fb_bounded_gate fb_hotplug_nub_parent fb_hotplug_poll \
  nvrmfb_hotplug_lifecycle nvrmfb_open_survives_failed_modeset scanout_reserve
do
  python3 "tools/test_$suite.py"
done
```

本机记录为 macOS SDK 26.5、Apple Clang 21.0.0、x86_64，原版和实验版编译与链接零警告。以上七项上游测试和额外模拟测试通过。模拟测试覆盖开关匹配、断开状态、EDID 损坏、无合适时序、通道占用、重试上限、提交失败和重复接入。无法模拟真实 GPU 时序、WindowServer 或电源状态。

## 从构建产物到实机

输出是未签名的单个帧缓冲模块，必须匹配其余系统驱动。**没有通过恢复引导测试时，请停在这里。** 本仓库不自动写入系统。下面记录本机操作顺序，便于复核。

1. 在原始驱动能工作的系统上，备份原始 EFI 配置、NVRMFB 和辅助内核缓存，记录各自摘要。先确认原模块与固定源码构建的基线相符。
2. 在临时目录复制系统现有扩展，只替换其中的 NVRMFB。按[上游安装器的预检流程](https://github.com/nullmoth/nvidia-macos-driver/blob/f2ca179bedcfb96eeff35aec2947648a434850c2/package/install.sh#L425-L441)试构建辅助内核缓存，核对旧缓存中的扩展没有遗漏。
3. 在可恢复的测试系统中部署同版的实验模块，保留系统要求的属主和权限。从实际系统扩展目录重建缓存，并用 `kmutil inspect` 核对新旧组件标识和版本。预检用缓存内有临时路径，不能直接拿来替换正式缓存。版本号相同也不代表补丁已经写入，需核对模块摘要和缓存内的补丁标记。
4. 在测试引导副本加入 `nvfbfirst=0x400`，只保留一份该参数。重启使新缓存生效。仅重启 WindowServer 不能加载新模块。
5. 先拔线启动，确认内屏正常和日志中出现 `first-hdmi: reserved offline fb0`。进入桌面再插线，核对 `0x400 online`、系统显示器列表及真实外屏画面，再做一次拔插。异常时按[恢复顺序](efi.md#恢复顺序)处理。

## 可复核的构建指纹

| 对象 | SHA-256 |
| --- | --- |
| 固定版本原始 nvrm-fb.cpp | `3c6276ff507966a8b72c64486a2c3bf5fe3d760aab23aa3019948f66a8c6d9b1` |
| 补丁后的 nvrm-fb.cpp | `8a615107c258a7aea1fa3d06a0c5021d846cb0ac59907403730281739e17ade6` |
| 本机实测 NVRMFB 可执行文件 | `3fe99c0a24faf5a10c6342386c708bc5d13a7fa1287bdaafa35878b0b3c8d9ed` |

不同 SDK 和编译器可能产生不同二进制摘要。原版源文件摘要不符时，先核实版本，不要强行套用偏移。
