#!/usr/bin/env python3
"""Verify a Skyward image built for lmi.

Checks boot header v2, partition size, AVB footer/content hash, the Skyward
binary version in the ramdisk and the lmi device config.
"""
import hashlib
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

PS = 4096
EXPECTED_SIZE = 134217728
STOCK_KERNEL_SHA256 = "47948d1acfb3934b376afa2481eb0e27370cdac878997db82fbfeafad14b37e7"


def align(x):
    return (x + PS - 1) // PS * PS


def cpio_file(cpio, name):
    with open(cpio, "rb") as f:
        out = subprocess.run(
            ["cpio", "-i", "--quiet", "--to-stdout", name],
            stdin=f, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False,
        ).stdout
    return out


def main():
    img_path = sys.argv[1]
    dev_toml = sys.argv[2] if len(sys.argv) > 2 else "devices/lmi.toml"
    img = Path(img_path).read_bytes()
    assert len(img) == EXPECTED_SIZE, f"size {len(img)} != {EXPECTED_SIZE}"
    h = img[:PS]
    header_version = int.from_bytes(h[40:44], "little")
    assert header_version == 2, f"header version {header_version} != 2"
    page_size = int.from_bytes(h[36:40], "little")
    assert page_size == PS
    ks = int.from_bytes(h[8:12], "little")
    rs = int.from_bytes(h[16:20], "little")
    ram_off = align(PS + ks)
    kernel = img[PS:PS + ks]
    ramdisk_gz = img[ram_off:ram_off + rs]

    footer = img[-64:]
    assert footer[:4] == b"AVBf", "missing AVB footer"
    orig_sz = int.from_bytes(footer[12:20], "big")
    vb_off = int.from_bytes(footer[20:28], "big")
    vb_sz = int.from_bytes(footer[28:36], "big")
    assert vb_off == orig_sz, "AVB vbmeta offset mismatch"
    vb = img[vb_off:vb_off + vb_sz]
    assert vb[:4] == b"AVB0", "missing vbmeta"
    assert vb[388:396] == b"recovery", "vbmeta partition is not recovery"
    content_hash = hashlib.sha256(img[:orig_sz]).digest()
    assert vb[396:428] == content_hash, "AVB content hash mismatch"
    assert vb[428:460] == hashlib.sha256(content_hash + img[:orig_sz]).digest(), "AVB signature mismatch"

    tmp = Path(tempfile.mkdtemp(prefix="skyward-verify-"))
    try:
        cpio = tmp / "ramdisk.cpio"
        cpio.write_bytes(__import__("gzip").decompress(ramdisk_gz))
        binary = cpio_file(cpio, "system/bin/recovery")
        assert b"0.6.2" in binary, "Skyward 0.6.2 marker missing from recovery binary"
        cfg = cpio_file(cpio, "skyward/device.toml").decode(errors="replace")
        assert 'codename = "lmi"' in cfg, "device config is not lmi"
        assert "aw8697" in cfg, "lmi haptics config missing"
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)

    kernel_sha = hashlib.sha256(kernel).hexdigest()
    expected_kernel = os.environ.get("EXPECTED_KERNEL_SHA256", STOCK_KERNEL_SHA256)
    if expected_kernel:
        assert kernel_sha == expected_kernel, f"kernel {kernel_sha} != expected {expected_kernel}"

    print(f"image_size={len(img)}")
    print("header_version=2")
    print(f"kernel_size={ks}")
    print(f"kernel_sha256={kernel_sha}")
    print(f"ramdisk_size={rs}")
    print(f"ramdisk_sha256={hashlib.sha256(ramdisk_gz).hexdigest()}")
    print(f"image_sha256={hashlib.sha256(img).hexdigest()}")
    print("avb=ok")
    print("binary_version=0.6.2")
    print("device=lmi")
    print("OK")


if __name__ == "__main__":
    main()
