# XG-040G-MD tcboot 无串口迁移

[面向用户的安装教程](../../README.md#tcboot-无串口迁移到-pbs05-u-boot)

网页是过渡版 LuCI 的一个页面。已登录用户通过独立的 `xg-migration` RPC 对象操作。后端只接受 `preflight`、`status` 和 `start`，使用固件内固定的 pbs05 文件，执行前重新验证哈希与 MTD 布局。写入开始后，同一开机周期内的重复请求会被拒绝。写入和读回都成功后才自动重启。

## 构建网页过渡镜像

需要 Rust（含 `aarch64-unknown-linux-musl`）、Git、Python 3、SquashFS Tools 4.7.x 和 OpenWrt 的 `fwtool`。可在 Linux 或 macOS 上构建。先从[发布页](https://github.com/xiangtailiang/OpenWrt-for-XG-040G-MD/releases/tag/tcboot-to-pbs05-v2026.07-4)下载基础过渡版；打包脚本会核对其固定 SHA‑256。

```sh
rustup target add aarch64-unknown-linux-musl
./migration/tcboot/build-stock2ubi.sh "$PWD/stock2ubi"
python3 migration/tcboot/build-web-image.py \
  openwrt-r0-1b5709c-xg-040g-md-tcboot-transition-sysupgrade.bin \
  stock2ubi \
  openwrt-r0-1b5709c-xg-040g-md-tcboot-web-migration-sysupgrade.bin
```

`stock2ubi.patch` 基于 [pbs05/an758x-stock2ubi v0.1.14](https://github.com/pbs05/an758x-stock2ubi/tree/v0.1.14)，使用上游 GPL-2.0-only 许可。它为 tcboot 布局增加地址、坏块和权限预检，并保留上游的 NAND 写后校验；写入入口不启动独立 HTTP 服务。网页和 RPC 脚本位于 `overlay/`。完整系统的内核和分区设备树沿用基础过渡版。
