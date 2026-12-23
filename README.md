# Skyward Recovery for Redmi K30 Pro / POCO F2 Pro (lmi)

Skyward 是用 Rust 从零实现的 Android Recovery（上游 [kirklin/skyward](https://github.com/kirklin/skyward)）。
本仓库保存 lmi 的设备配置、修复补丁和已构建镜像，并通过 GitHub Actions 自动跟踪上游最新源码。

## 自动构建

`.github/workflows/build.yml`：

- 拉取上游 `kirklin/skyward` 的 `main`（支持手动指定 ref）
- 应用 `patches/0001-skip-detach-on-boot-partitions.patch`（A-only 启动分区安装修复）
- 用 Rust 1.100 + Android NDK r29 + cargo-ndk 编译 `aarch64-linux-android` 的 `skyward` 服务
- 以 Release 里的 lmi 底座镜像为基础，替换 `system/bin/recovery` 并更新 AVB
- 上传 `skyward-lmi-latest.img` 产物

触发方式：修改 workflow、每周定时、或 Actions 页面手动 `Run workflow`。

## 当前发布镜像

- Release：**v0.6.2-lmi**，`skyward-lmi-0.6.2.img`
- 内核：`4.19.325-fuzhi-20261026+`
- SM8250、A-only、独立 recovery 分区
- 功能：刷 zip / 分区、MTP、截图、日志、振动（aw8697）
- 暂不支持：加密 /data 解密、WLAN、OTA

## 刷入

```bash
fastboot flash recovery skyward-lmi-0.6.2.img
fastboot reboot recovery
```

lmi 有独立 `recovery` 分区，刷 `recovery`，不要刷 `boot`。
不要用空 vbmeta 关闭校验；需要时用系统/Rom 作者提供的 `vbmeta.img`。

## 手动构建

```bash
git clone https://github.com/kirklin/skyward.git
cd skyward
git apply ../skyward-recovery-lmi/patches/0001-skip-detach-on-boot-partitions.patch
# 按上游 README 准备 Rust 1.100、Android NDK r29、cargo-ndk
cargo ndk -t arm64-v8a --platform 30 build --release -p skyward

cd ..
python3 skyward-recovery-lmi/scripts/repack.py \
  skyward-lmi-0.6.2.img \
  skyward/target/aarch64-linux-android/release/skyward \
  skyward-lmi-latest.img \
  skyward-recovery-lmi/devices/lmi.toml
```

## 校验

```bash
sha256sum skyward-lmi-0.6.2.img
# 68183a8fc4a9c3f02e664280a769654cf8caa4e9fdd31607b5bc76cb0e358fc7
```
