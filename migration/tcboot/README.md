# XG-040G-MD tcboot 无串口迁移

[面向用户的安装教程](../../README.md#tcboot-无串口迁移到-pbs05-u-boot)

网页是过渡版 LuCI 的一个页面。已登录用户通过独立的 `xg-migration` RPC 对象操作。`read_mac` 只读旧 `env` 分区并返回唯一有效的 `ethaddr`，这是 tcboot 配置 `lan1` 使用的基础地址。`preflight` 和 `start` 使用固件内固定的 pbs05 文件，执行前重新验证哈希与 MTD 布局。写入开始后，同一开机周期内的重复请求会被拒绝。写入和读回都成功后才自动重启。

## 构建网页过渡镜像

需要 Rust（含 `aarch64-unknown-linux-musl`）、Git、Python 3、SquashFS Tools 4.7.x 和 OpenWrt 的 `fwtool`。可在 Linux 或 macOS 上构建。先从[发布页](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/tag/tcboot-to-pbs05-v2026.07-4)下载基础过渡版；打包脚本会核对其固定 SHA‑256。

```sh
rustup target add aarch64-unknown-linux-musl
./migration/tcboot/build-stock2ubi.sh "$PWD/stock2ubi"
python3 migration/tcboot/build-web-image.py \
  openwrt-r0-1b5709c-xg-040g-md-tcboot-transition-sysupgrade.bin \
  stock2ubi \
  openwrt-r0-1b5709c-xg-040g-md-tcboot-web-migration-ri-v2-sysupgrade.bin
```

`stock2ubi.patch` 基于 [pbs05/an758x-stock2ubi v0.1.14](https://github.com/pbs05/an758x-stock2ubi/tree/v0.1.14)，使用上游 GPL-2.0-only 许可。它为 tcboot 布局增加地址、坏块和权限预检，并保留上游的 NAND 写后校验；写入入口不启动独立 HTTP 服务。网页和 RPC 脚本位于 `overlay/`。完整系统的内核和分区设备树沿用基础过渡版。

打包时会在升级元数据中保留 `nokia,xg-040g-md-tcboot`，并加入旧固件使用的 `bell,xg-040g-md`。使用旧板名的设备仍需核对 tcboot 分区布局和 NAND 型号。

## 缺少原厂 RI 时准备恢复页 MAC

在 LuCI 的引导迁移页核对自动填入的 MAC，点击 **下载 ri.bin**。v2 读不到原厂 MAC 时，页面会在浏览器中生成本地单播地址。请保留下载的文件供日后使用，重新打开页面可能会生成另一个地址。也可用 [create-ri.html](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/download/tcboot-to-pbs05-v2026.07-4/create-ri.html) 离线生成。两种方式都在浏览器里生成填充 `FF` 的 `0x40000` 字节文件，仅从 `0x3E` 开始填入 6 字节 MAC。重建正式 UBI 后，首次重启前在 pbs05 恢复页的「板级数据 → ri」写入。此步骤仅适用于这里使用的 XG‑040G‑MD 引导版本。 [MAC 读取位置](https://github.com/pbs05/uboot-an758x/blob/v2026.07-4/board/airoha/an7581/an7581_nokia_xg-040g-md.env#L11-L12) · [RI 卷大小](https://github.com/pbs05/uboot-an758x/blob/v2026.07-4/arch/arm/dts/an7581-nokia-xg-040g-md-u-boot.dtsi#L19-L24)
