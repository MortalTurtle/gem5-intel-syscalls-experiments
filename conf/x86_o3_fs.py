#!/usr/bin/env python3
"""Full-system x86 configuration for INT 0x80 / SYSENTER / SYSCALL tests."""

import argparse
from pathlib import Path

from gem5.components.boards.x86_board import X86Board
from gem5.components.cachehierarchies.classic.private_l1_private_l2_cache_hierarchy import (
    PrivateL1PrivateL2CacheHierarchy,
)
from gem5.components.memory.single_channel import SingleChannelDDR3_1600
from gem5.components.processors.cpu_types import CPUTypes
from gem5.components.processors.simple_switchable_processor import SimpleSwitchableProcessor
from gem5.isas import ISA
from gem5.resources.resource import DiskImageResource, KernelResource
from gem5.simulate.simulator import Simulator


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_KERNEL = ROOT / "resources" / "vmlinux"
DEFAULT_DISK_IMAGE = ROOT / "resources" / "x86-ubuntu.img"
MECHANISMS = ("int", "sysenter", "syscall")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Run one x86 system-call benchmark in gem5 full-system mode"
    )
    parser.add_argument(
        "--mechanism",
        required=True,
        choices=MECHANISMS,
        help="System-call entry mechanism to benchmark",
    )
    parser.add_argument(
        "--kernel", type=Path, default=DEFAULT_KERNEL,
        help=f"Local x86 Linux kernel (default: {DEFAULT_KERNEL})",
    )
    parser.add_argument(
        "--disk-image", type=Path, default=DEFAULT_DISK_IMAGE,
        help=f"Local Ubuntu disk image (default: {DEFAULT_DISK_IMAGE})",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    kernel_path = args.kernel.expanduser().resolve()
    disk_path = args.disk_image.expanduser().resolve()

    if not kernel_path.is_file():
        raise FileNotFoundError(f"Kernel not found: {kernel_path}")
    if not disk_path.is_file():
        raise FileNotFoundError(f"Disk image not found: {disk_path}")

    cache_hierarchy = PrivateL1PrivateL2CacheHierarchy(
        l1d_size="32KiB",
        l1i_size="32KiB",
        l2_size="256KiB",
    )

    memory = SingleChannelDDR3_1600(size="2GiB")

    processor = SimpleSwitchableProcessor(
        starting_core_type=CPUTypes.TIMING,
        switch_core_type=CPUTypes.O3,
        num_cores=1,
        isa=ISA.X86,
    )

    board = X86Board(
        clk_freq="3GHz",
        processor=processor,
        memory=memory,
        cache_hierarchy=cache_hierarchy,
    )

    kernel = KernelResource(
        local_path=str(kernel_path),
        architecture=ISA.X86,
    )
    disk_image = DiskImageResource(
        local_path=str(disk_path),
        root_partition="1",
    )

    guest_binary = f"/root/test_{args.mechanism}"
    readfile_contents = f"""#!/bin/bash
set +e

M5=/sbin/m5
if [ ! -x "$M5" ]; then
    M5=$(command -v m5)
fi
if [ -z "$M5" ]; then
    echo "ERROR: gem5 m5 utility was not found"
    exit 127
fi

echo "Starting {args.mechanism} system-call experiment"
uname -a
"$M5" resetstats

{guest_binary}
TEST_RC=$?

"$M5" dumpstats
echo "TEST_RETURN_CODE=$TEST_RC"
echo "Experiment completed"
"$M5" exit
"""

    board.set_kernel_disk_workload(
        kernel=kernel,
        disk_image=disk_image,
        readfile_contents=readfile_contents,
    )

    simulator = Simulator(board=board)
    simulator.run()


if __name__ == "__main__" or __name__ == "__m5_main__":
    main()
