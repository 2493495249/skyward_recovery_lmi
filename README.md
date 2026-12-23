# Skyward Recovery for Redmi K30 Pro / POCO F2 Pro (lmi)

Skyward 是用 Rust 从零实现的 Android Recovery（上游 [kirklin/skyward](https://github.com/kirklin/skyward)）。
本仓库保存 lmi 的设备配置、修复补丁和已构建镜像。

## 版本

- Skyward **0.6.2**（lmi 适配版，含 A-only 安装修复）
- 内核：`4.19.325-fuzhi-20261026+`（lmi / FZKernel）
- 架构：SM8250、A-only、动态分区、独立 recovery 分区
- 功能：刷 zip / 分区、MTP、截图、日志、振动（aw8697）
- 暂不支持：加密 /data 解密、WLAN、OTA

镜像下载见本仓库 **Releases**（`skyward-lmi-0.6.2.img`）。

## 刷入

```bash
fastboot flash recovery skyward-lmi-0.6.2.img
fastboot reboot recovery
```

lmi 有独立 `recovery` 分区，刷 `recovery`，不要刷 `boot`。
不要用空 vbmeta 关闭校验；需要时用系统/Rom 作者提供的 `vbmeta.img`。

## 构建

源码使用上游 `kirklin/skyward`（`main`，版本 0.6.1+），应用本仓库补丁：

```bash
git clone https://github.com/kirklin/skyward.git
cd skyward
git apply ../skyward-recovery-lmi/patches/0001-skip-detach-on-boot-partitions.patch
```

按上游 README 准备 Rust（`rust-toolchain.toml`）、Android NDK r29 和 `cargo-ndk`，然后：

```bash
cargo ndk -t arm64-v8a --platform 30 build --release -p skyward
cargo build --release -p skyward-pack
```

打包（`--stock` 用 lmi 的 TWRP 底座，`--kernel-blob` 用 lmi 内核 Image）：

```bash
./build.sh stock-recovery.img kernel/Image
```

`build.sh` 会生成 `skyward-lmi.img`。`devices/lmi.toml` 是本次镜像使用的设备配置。

## 校验

```bash
sha256sum -c skyward-lmi-0.6.2.img.sha256
```
