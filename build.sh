#!/bin/sh
# Build a Skyward image for lmi.
# Usage: ./build.sh <stock-recovery.img> <kernel Image or boot.img>
set -e
STOCK=${1:?usage: build.sh <stock-recovery.img> <kernel Image or boot.img>}
KERNEL=${2:?usage: build.sh <stock-recovery.img> <kernel Image or boot.img>}

NDK=${ANDROID_NDK_HOME:?set ANDROID_NDK_HOME (Android NDK r29)}
export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang"

cargo ndk -t arm64-v8a --platform 30 build --release -p skyward
cargo build --release -p skyward-pack

case "$KERNEL" in
  *.img) KERNEL_ARGS="--kernel $KERNEL --keep-cmdline" ;;
  *)     KERNEL_ARGS="--kernel-blob $KERNEL" ;;
esac

./target/release/skyward-pack recovery \
  --stock "$STOCK" \
  --custom-ramdisk \
  $KERNEL_ARGS \
  --binary target/aarch64-linux-android/release/skyward \
  --config devices/lmi.toml \
  --font resources/fonts/MiSansVF.ttf \
  --mono resources/fonts/KirkMono-Regular.ttf \
  --mono-license resources/fonts/KirkMono-OFL.txt \
  --out skyward-lmi.img
