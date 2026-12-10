#!/usr/bin/env python3
"""Download the x86 Ubuntu image and Linux kernel used by this project."""

import argparse
import sys
import traceback
from pathlib import Path

from gem5.resources.downloader import get_resource

DISK_RESOURCE = "x86-ubuntu-18.04-img"
KERNEL_RESOURCE = "x86-linux-kernel-5.4.49"


def main() -> int:
    parser = argparse.ArgumentParser(description="Загрузка ресурсов gem5")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--disk-name", default="x86-ubuntu.img")
    parser.add_argument("--kernel-name", default="vmlinux")
    args = parser.parse_args()

    out = args.out.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)

    disk_path = out / args.disk_name
    kernel_path = out / args.kernel_name

    print("=" * 60, flush=True)
    print("GEM5 RESOURCE DOWNLOADER", flush=True)
    print("=" * 60, flush=True)

    print("\n[1/2] Загрузка дискового образа", flush=True)
    print(f"ID: {DISK_RESOURCE}", flush=True)
    print(f"Путь: {disk_path}", flush=True)
    get_resource(resource_name=DISK_RESOURCE, to_path=str(disk_path))

    if not disk_path.is_file() or disk_path.stat().st_size == 0:
        raise FileNotFoundError(f"Дисковый образ не найден или пуст: {disk_path}")

    disk_size_gib = disk_path.stat().st_size / (1024**3)
    print(f"[OK] Дисковый образ: {disk_size_gib:.2f} GiB", flush=True)

    print("\n[2/2] Загрузка ядра Linux", flush=True)
    print(f"ID: {KERNEL_RESOURCE}", flush=True)
    print(f"Путь: {kernel_path}", flush=True)
    get_resource(resource_name=KERNEL_RESOURCE, to_path=str(kernel_path))

    if not kernel_path.is_file() or kernel_path.stat().st_size == 0:
        raise FileNotFoundError(f"Ядро не найдено или пусто: {kernel_path}")

    kernel_size_mib = kernel_path.stat().st_size / (1024**2)
    print(f"[OK] Ядро: {kernel_size_mib:.2f} MiB", flush=True)

    print("\n" + "=" * 60, flush=True)
    print("ВСЕ РЕСУРСЫ УСПЕШНО ПОЛУЧЕНЫ", flush=True)
    print("=" * 60, flush=True)
    return 0


if __name__ == "__main__" or __name__ == "__m5_main__":
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        sys.exit(1)
