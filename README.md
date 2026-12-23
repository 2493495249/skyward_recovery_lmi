# Skyward Recovery for Redmi K30 Pro / POCO F2 Pro (lmi)

Skyward 是用 Rust 从零实现的 Android Recovery（上游 [kirklin/skyward](https://github.com/kirklin/skyward)）。
本仓库保存 lmi 的设备配置、修复补丁、重打包/校验脚本和已构建镜像，并通过 GitHub Actions 自动跟踪上游最新源码。

## 自动构建

`.github/workflows/build.yml` 会：

1. 拉取上游 `kirklin/skyward` 的 `main`（可手动指定 ref）
2. 应用 `patches/0001-skip-detach-on-boot-partitions.patch`
3. 用 Rust 1.100 + Android NDK r29 + cargo-ndk 编译 `aarch64-linux-android` 的 `skyward`
4. 以 `base-0.6.2-stock` Release 里的 lmi 原版内核底座为基础，替换 `system/bin/recovery` 并更新 AVB
5. 运行 `scripts/verify.py` 校验，生成 img、zip、sha256 和 build-info 四类文件

触发方式：修改 workflow/脚本、每周定时、或 Actions 页面 `Run workflow`。

## 发布文件

每个最新构建的 Release 包含：

- `skyward-lmi-latest.img`：128 MiB 原始镜像，直接刷 recovery
- `skyward-lmi-latest.zip`：镜像的 zip 压缩包
- `skyward-lmi-latest.img.sha256`
- `skyward-lmi-latest-build-info.txt`：源码 commit、底座/内核/镜像校验值

底座镜像（内核/DTB/DTBO 不参与自动构建修改）见 `base/README.md`。

## 刷入

```bash
fastboot flash recovery skyward-lmi-latest.img
fastboot reboot recovery
```

lmi 有独立 `recovery` 分区，刷 `recovery`，不要刷 `boot`。
不要用空 vbmeta 关闭校验；需要时用系统/Rom 作者提供的 `vbmeta.img`。

## 手动构建

```bash
git clone https://github.com/kirklin/skyward.git
cd skyward
git apply ../skyward_recovery_lmi/patches/0001-skip-detach-on-boot-partitions.patch
# 按上游 README 准备 Rust 1.100、Android NDK r29、cargo-ndk
cargo ndk -t arm64-v8a --platform 30 build --release -p skyward

cd ..
python3 skyward_recovery_lmi/scripts/repack.py \
  skyward-lmi-0.6.2-stock.img \
  skyward/target/aarch64-linux-android/release/skyward \
  skyward-lmi-latest.img skyward_recovery_lmi/devices/lmi.toml
python3 skyward_recovery_lmi/scripts/verify.py skyward-lmi-latest.img
```

## 校验

```bash
sha256sum -c skyward-lmi-latest.img.sha256
```
