#!/usr/bin/env python3

import argparse
from pathlib import Path

from gem5.components.boards.x86_board import X86Board
from gem5.components.cachehierarchies.classic.private_l1_private_l2_cache_hierarchy import (
    PrivateL1PrivateL2CacheHierarchy,
)
from gem5.components.memory.single_channel import SingleChannelDDR3_1600
from gem5.components.processors.cpu_types import CPUTypes
from gem5.components.processors.simple_processor import SimpleProcessor
from gem5.isas import ISA
from gem5.resources.resource import DiskImageResource, KernelResource
from gem5.simulate.simulator import Simulator

ROOT = Path(__file__).resolve().parents[1]

MECHANISMS = ("int", "sysenter", "syscall")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mechanism",
        required=True,
        choices=MECHANISMS,
    )

    parser.add_argument(
        "--kernel",
        type=Path,
        default=ROOT / "resources/vmlinux",
    )

    parser.add_argument(
        "--disk-image",
        type=Path,
        default=ROOT / "resources/x86-ubuntu.img",
    )

    args = parser.parse_args()

    kernel_path = args.kernel.resolve()
    disk_path = args.disk_image.resolve()

    if not kernel_path.is_file():
        raise FileNotFoundError(kernel_path)

    if not disk_path.is_file():
        raise FileNotFoundError(disk_path)

    # Cache hierarchy
    cache = PrivateL1PrivateL2CacheHierarchy(
        l1d_size="32KiB",
        l1i_size="32KiB",
        l2_size="256KiB",
    )

    # RAM
    memory = SingleChannelDDR3_1600(
        size="2GiB",
    )

    processor = SimpleProcessor(
        cpu_type=CPUTypes.ATOMIC,
        num_cores=1,
        isa=ISA.X86,
    )

    # X86 machine
    board = X86Board(
        clk_freq="3GHz",
        processor=processor,
        memory=memory,
        cache_hierarchy=cache,
    )

    kernel = KernelResource(
        local_path=str(kernel_path),
        architecture=ISA.X86,
    )

    disk = DiskImageResource(
        local_path=str(disk_path),
        root_partition="1",
    )

    binary = f"/root/test_{args.mechanism}"

    readfile = f"""#!/bin/bash
        set +e
        M5=/sbin/m5
        if [ ! -x "$M5" ]; then
            M5=$(command -v m5)
        fi
        if [ -z "$M5" ]; then
            echo "ERROR: m5 not found"
            exit 127
        fi
        echo "===== SYSTEM ====="
        uname -a
        echo "===== BENCHMARK ====="
        echo "MECHANISM={args.mechanism}"
        # Reset statistics immediately before the benchmark.
        "$M5" resetstats
        {binary}
        TEST_RC=$?
        # Save statistics after the benchmark.
        "$M5" dumpstats
        echo "TEST_RETURN_CODE=$TEST_RC"
        echo "===== BENCHMARK FINISHED ====="
        "$M5" exit
        """

    board.set_kernel_disk_workload(
        kernel=kernel,
        disk_image=disk,
        readfile_contents=readfile,
    )

    simulator = Simulator(
        board=board,
    )

    simulator.run()


if __name__ == "__main__" or __name__ == "__m5_main__":
    main()
