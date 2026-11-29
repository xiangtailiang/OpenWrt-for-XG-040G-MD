# OpenWrt for XG-040G-MD

Nokia/Bell XG-040G-MD 的旧版 tcboot 固件归档与迁移指南。

> [!IMPORTANT]
> **旧版 tcboot 固件已停止维护。** 历史镜像和迁移工具继续保留，旧仓库的定时构建已停用，手动和提交触发仍保留。
>
> 仍在使用 tcboot 的设备需要先备份并切换到 UBI 布局。请按[无串口迁移教程](#tcboot-无串口迁移到-pbs05-u-boot)操作，避免在旧布局下强刷 UBI 镜像。

## 新版定制固件索引

**Nokia XG-040G-MD (UBI)**

新版定制固件在独立仓库构建，每日直接跟踪官方 OpenWrt 的 `main` 分支。固件保留 Argon、HomeProxy、PassWall、OpenClash 等定制选项。 [官方 OpenWrt 源码](https://github.com/openwrt/openwrt/tree/main)

| 入口 | 用途 |
| --- | --- |
| [主线定制版仓库](https://github.com/xiangtailiang/OpenWrt-XG-040G-MD-UBI) | 查看插件配置与安装说明 |
| [定制固件下载](https://github.com/xiangtailiang/OpenWrt-XG-040G-MD-UBI/releases) | 下载已发布的 UBI 快照与 SHA-256 校验文件 |
| [每日构建记录](https://github.com/xiangtailiang/OpenWrt-XG-040G-MD-UBI/actions/workflows/daily-main.yml) | 查看构建进度与日志 |
| [OpenWrt 官方固件选择器](https://firmware-selector.openwrt.org/?id=nokia_xg-040g-md-ubi&target=airoha%2Fan7581&version=SNAPSHOT) | 下载未定制的官方 UBI 快照 |

## 旧版 tcboot 固件归档

旧版包括 OpenWrt 25.12 和主线快照，提供 LuCI、Argon、HomeProxy 和 PassWall 等插件，并包含针对 SkyHigh SPI NAND 的读取兼容补丁。历史镜像适用于旧 tcboot 布局，供恢复或迁移使用。 [历史固件与过渡镜像](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases)

### 旧版刷机说明

1. **刷入 U-Boot**: [点击参考通用的 XG-040G-MD 刷机教程](https://nwrt.kuroneko.host/flashdocs/XG-040G-MD.html)
2. **刷入系统**: 在 U-Boot Web 恢复界面中，上传并刷入本仓库 Release 页面发布的 **factory** 固件。

> [!WARNING]
> **进入 U-Boot 的正确方法：**
> 给路由器通电等 **3秒钟** 后，再按住 reset 键不放。
> **千万不要**按住 reset 键再通电，否则机器会进入底层的“救砖模式”（MaskROM/Emergency 模式），将无法进入 U-Boot Web 界面。

## tcboot 无串口迁移到 pbs05 U-Boot

该流程适用于 **Nokia/Bell XG-040G-MD（AN7581）** 已运行 `nokia,xg-040g-md-tcboot` 的设备。先在 LuCI 核对设备型号；如需进一步核对，通过 SSH 运行 `cat /tmp/sysinfo/board_name /proc/mtd`。确认分区为 `bootloader`（512 KiB）、`env`（512 KiB）、`ubi`（255 MiB）。目前仅面向 **256 MiB SkyHigh SPI NAND**，该版本实机已完成过渡系统、引导和 ImmortalWrt 的迁移验证。

| 下载 | 用途 |
| --- | --- |
| [tcboot 过渡版（LuCI 一键迁移与 RI 下载）](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/download/tcboot-to-pbs05-v2026.07-4/openwrt-r0-1b5709c-xg-040g-md-tcboot-web-migration-ri-sysupgrade.bin) | 从现有 tcboot OpenWrt 的 LuCI 安装。包含一键迁移和最小 RI 下载。 [镜像 SHA-256](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/download/tcboot-to-pbs05-v2026.07-4/openwrt-r0-1b5709c-xg-040g-md-tcboot-web-migration-ri-sysupgrade.bin.sha256) |
| [实机验证的基础过渡版](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/download/tcboot-to-pbs05-v2026.07-4/openwrt-r0-1b5709c-xg-040g-md-tcboot-transition-sysupgrade.bin) | 保留已验证的 tcboot 布局，并内置 `/pbs05-migration/check`。适合复现只读预检。 |
| [旧过渡版 SHA-256 校验文件](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/download/tcboot-to-pbs05-v2026.07-4/SHA256SUMS) | 核对基础过渡版和旧版 LuCI 过渡镜像。 |
| [最小 RI 生成器（离线网页）](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/download/tcboot-to-pbs05-v2026.07-4/create-ri.html) | 无法使用新版 LuCI 的 RI 下载时，在电脑用浏览器打开，可从旧 `env.bin` 导入或手动输入本机 MAC。 |
| [pbs05 U-Boot v2026.07-4](https://github.com/pbs05/uboot-an758x/releases/tag/v2026.07-4) | 下载 XG-040G-MD 的 `an7581-nokia-xg-040g-md-bl31-u-boot.fip`，重建 UBI 后写回同版 FIP。 |
| [OpenWrt 官方主线（推荐迁移目标）](https://firmware-selector.openwrt.org/?id=nokia_xg-040g-md-ubi&target=airoha%2Fan7581&version=SNAPSHOT) | 选择 Nokia XG-040G-MD (UBI) 的 `squashfs-sysupgrade.itb`。 |
| [已实机验证的 ImmortalWrt 固件](https://github.com/DenzelVincent/ImmortalWrt-firmware-build/releases/tag/ImmortalWrt_SNAPSHOT_XG-040G-MD_2026-11-21-18-59) | 解包并使用 `nokia_xg-040g-md-ubi-squashfs-sysupgrade.itb`。 |

> [!WARNING]
> 写引导和重建 UBI 时保持供电。写引导失败时，先保持设备通电，保留日志；如果新引导无法启动，可能需要 3.3 V USB-TTL 通过 BootROM 恢复。重建 UBI 会清除旧系统和配置。

### 1. 备份并安装过渡版

1. 用网线直连 LAN2 或 LAN3。备份 OpenWrt 配置和现有 NAND 分区，至少保存 `bootloader`、`env` 和 `ubi` 的备份到电脑。有原厂 `ri` 或 `bosa` 时一并保存。
2. 在当前 OpenWrt 的 **系统 → 备份/升级** 上传上表的 **tcboot 过渡版 sysupgrade**。通过 LuCI 的兼容性检查后开始升级。等待重启，按原 LAN 地址重新登录。实测为 `192.168.1.1`。过渡版基于 `r0-1b5709c`，把 `mtd0` 的 `bootloader` 设置为可写。

### 2. 只读预检并迁移引导

1. 登录过渡版 LuCI，打开 **系统 → XG-040G-MD 引导迁移**。有本机原厂 `ri` 时优先使用备份。缺少备份时，在 **准备恢复页的 RI** 栏核对自动填入的本机网口 MAC，点击 **下载 ri.bin**，确认文件已经保存到电脑。若未自动填入，可根据机身标签或备份手动输入。找不到原地址时，可用上表的离线生成器为这台设备生成独立的本地单播地址。
2. 点击 **只读预检**。工具检查机型、分区布局、写权限、引导文件哈希，以及 BL2 首块和临时 UBI 的六个擦除块。也可通过 SSH 执行 `/pbs05-migration/check`。
3. 预检通过且 RI 已保存后，点击 **一键迁移引导 → 确认写入**。过渡版内置了本机型和版本的 preloader 与 FIP。工具将 BL2 和临时 FIP 写入指定区域，逐块读回校验，成功后自动重启。状态不明或显示失败时，保持供电。
4. 把电脑的有线 IPv4 设为 `192.168.0.2/24`，网关留空。打开 [pbs05 恢复页](http://192.168.0.1/)，首次启动可能要等约一分钟。能打开恢复页后，再继续重建 UBI。

### 3. 重建 UBI 并安装目标系统

1. 在 pbs05 恢复页点击 **重建 UBI**，等页面报告完成。
2. 在 **刷写 U-Boot** 上传同版本的 `an7581-nokia-xg-040g-md-bl31-u-boot.fip`，等写入和读回校验通过。新建的 UBI 需要这份 FIP 才能在下次上电启动 U-Boot。
3. **首次重启前，在「板级数据 → ri」写入带有效 MAC 的 `ri.bin`，等待写入校验完成。** 优先使用本机原厂备份。缺少原厂备份时，使用迁移引导前下载的最小 RI。有本机原厂 `bosa` 时，可以在「板级数据 → bosa」单独恢复。
4. 在 **刷写系统** 上传官方主线的 `nokia_xg-040g-md-ubi-squashfs-sysupgrade.itb`，等写入完成后点击 **重启**。如需复现实机验证，也可以使用上表的 ImmortalWrt UBI 镜像。
5. 对上表的 ImmortalWrt 版本，把电脑网口改为 `10.0.0.2/24`，访问 [LuCI 登录页](http://10.0.0.1/cgi-bin/luci/)。其他固件的默认地址以其发布说明为准。上述实机验证使用的是 ImmortalWrt，确认了有线管理页和 SSH 端口可达。PON 注册未验证。
6. 验证恢复页时，将电脑有线 IPv4 改回 `192.168.0.2/24`。路由器断电后重新上电，约一秒后按住 Reset，打开 [pbs05 恢复页](http://192.168.0.1/)。

> [!IMPORTANT]
> 重建 UBI 会创建一个空 RI。pbs05 会从 RI 读取恢复页的网口 MAC，留空会读到 `FF:FF:FF:FF:FF:FF`，导致即使按对 Reset、U-Boot 进入 Web 恢复，浏览器也可能打不开 `192.168.0.1`。准备好的 RI 应在重建后写入，写完后勿再次重建。最小 RI 只恢复网口 MAC，原厂光口身份和校准仍需本机备份。

[迁移脚本与打包说明](migration/tcboot/README.md) · [pbs05 首次安装文档](https://github.com/pbs05/uboot-an758x/blob/v2026.07-4/README.md#installation--刷入)

## 旧版界面截图

### 系统概览
![System Overview](shot/shot1.png)

### 接口与网络
![Interfaces](shot/shot2.png)

## Docs

- `docs/npu-firmware-load.md`: NPU 固件加载报错（`-2`）分析与修复记录
