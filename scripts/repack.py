#!/usr/bin/env python3
"""Replace /system/bin/recovery in the lmi Skyward base image with a new binary.

The boot image header (v2), kernel, dtbo, dtb and the AVB footer are kept; the
ramdisk is rebuilt with the new Skyward binary and the AVB hash is updated.
"""
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

PS = 4096


def align(x: int) -> int:
    return (x + PS - 1) // PS * PS


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def extract_ramdisk(img: bytes) -> bytes:
    ks = int.from_bytes(img[8:12], "little")
    rs = int.from_bytes(img[16:20], "little")
    off = align(PS + ks)
    return img[off:off + rs]


def rebuild(base: bytes, new_ramdisk_gz: bytes) -> bytes:
    PS = 4096
    def al(x):
        return (x + PS - 1) // PS * PS

    d = base
    IMG = len(d)
    h = d[:PS]
    ks = int.from_bytes(h[8:12], "little")
    rs = int.from_bytes(h[16:20], "little")
    rdtbo_size = int.from_bytes(h[1632:1636], "little")
    rdtbo_off_old = int.from_bytes(h[1636:1644], "little")
    dtb_size = int.from_bytes(h[1648:1652], "little")
    page_size = int.from_bytes(h[36:40], "little")
    assert page_size == PS
    ft = d[IMG - 64:IMG]
    orig_sz = int.from_bytes(ft[12:20], "big")
    vb_off_old = int.from_bytes(ft[20:28], "big")
    vb_sz = int.from_bytes(ft[28:36], "big")
    assert vb_off_old == orig_sz
    ram_off = al(PS + ks)
    dtbo_old = d[rdtbo_off_old:rdtbo_off_old + rdtbo_size]
    dtb_old_off = al(rdtbo_off_old + rdtbo_size)
    dtb_old = d[dtb_old_off:dtb_old_off + dtb_size]
    kernel = d[PS:PS + ks]
    vb_old = d[vb_off_old:vb_off_old + vb_sz]

    new_rs = len(new_ramdisk_gz)
    new_dtbo_off = al(ram_off + new_rs)
    new_dtb_off = al(new_dtbo_off + rdtbo_size)
    content_end = new_dtb_off + dtb_size
    new_orig_sz = orig_sz if content_end <= orig_sz else al(content_end)
    new_vb_off = new_orig_sz
    assert new_vb_off + vb_sz <= IMG - 64, (new_vb_off, vb_sz, IMG)

    img = bytearray(IMG)
    new_h = bytearray(h)
    struct.pack_into("<I", new_h, 16, new_rs)
    struct.pack_into("<Q", new_h, 1636, new_dtbo_off)
    img[:PS] = new_h
    img[PS:PS + ks] = kernel
    img[ram_off:ram_off + new_rs] = new_ramdisk_gz
    img[new_dtbo_off:new_dtbo_off + rdtbo_size] = dtbo_old
    img[new_dtb_off:new_dtb_off + dtb_size] = dtb_old

    content_hash = hashlib.sha256(bytes(img[:new_orig_sz])).digest()
    vb = bytearray(vb_old)
    assert vb[:4] == b"AVB0"
    assert struct.unpack(">QQ", vb[256:272]) == (2, 192)
    assert vb[388:396] == b"recovery"
    struct.pack_into(">Q", vb, 272, new_orig_sz)
    vb[396:428] = content_hash
    vb[428:460] = hashlib.sha256(content_hash + bytes(img[:new_orig_sz])).digest()
    img[new_vb_off:new_vb_off + vb_sz] = vb
    footer = bytearray(ft)
    struct.pack_into(">Q", footer, 12, new_orig_sz)
    struct.pack_into(">Q", footer, 20, new_vb_off)
    struct.pack_into(">Q", footer, 28, vb_sz)
    img[IMG - 64:IMG] = footer
    print(f"orig_sz={orig_sz} new_sz={new_orig_sz} ramdisk={new_rs} (old {rs})")
    return bytes(img)


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: repack.py <base.img> <new-skyward-binary> [out.img] [device.toml]")
    base_path, binary, out = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "skyward-lmi-latest.img")
    dev_toml = sys.argv[4] if len(sys.argv) > 4 else None
    base = Path(base_path).read_bytes()
    ramdisk_gz = extract_ramdisk(base)
    tmp = Path(tempfile.mkdtemp(prefix="skyward-repack-"))
    try:
        gz = tmp / "ramdisk.cpio.gz"
        cpio = tmp / "ramdisk.cpio"
        gz.write_bytes(ramdisk_gz)
        with open(cpio, "wb") as f:
            run(["gzip", "-dc", str(gz)], stdout=f)
        root = tmp / "root"
        root.mkdir()
        with open(cpio, "rb") as f:
            run(["cpio", "-idmu", "--quiet", "--no-absolute-filenames"], stdin=f, cwd=root)
        target = root / "system/bin/recovery"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(binary, target)
        os.chmod(target, 0o755)
        if dev_toml:
            dst = root / "skyward/device.toml"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dev_toml, dst)
            os.chmod(dst, 0o644)
        new_cpio = tmp / "ramdisk.new.cpio"
        with open(new_cpio, "wb") as f:
            run("find . -mindepth 1 -print0 | cpio --null -o --format=newc --owner=0:0 --quiet", shell=True, cwd=root, stdout=f)
        new_gz = tmp / "ramdisk.new.gz"
        with open(new_gz, "wb") as f:
            run(["gzip", "-9", "-n", "-c", str(new_cpio)], stdout=f)
        out_img = rebuild(base, new_gz.read_bytes())
        Path(out).write_bytes(out_img)
        print(f"wrote {out} ({len(out_img)} bytes) sha256={hashlib.sha256(out_img).hexdigest()}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
