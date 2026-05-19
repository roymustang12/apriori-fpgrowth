#!/usr/bin/env python3
"""Benchmark Apriori and FP-Growth at varying support thresholds and plot runtimes."""

import subprocess
import time
import os
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
APRIORI = os.path.join(HERE, "apriori", "apriori", "src", "apriori")
FPGROWTH = os.path.join(HERE, "fpgrowth", "fpgrowth", "src", "fpgrowth")
DATASET = os.path.join(HERE, "generated_transactions.dat")

SUPPORTS = [5, 10, 25, 50, 95]
REPEATS = 5


def time_run(executable, support):
    """Run executable at given support % and return median wall-clock seconds."""
    cmd = [executable, f"-s{support}", DATASET]
    timings = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        timings.append(time.perf_counter() - start)
    timings.sort()
    return timings[len(timings) // 2]


def write_output(executable, support, outfile):
    """Run executable at given support % and write frequent itemsets to outfile."""
    cmd = [executable, f"-s{support}", DATASET, outfile]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return outfile


def main():
    apriori_times = []
    fpgrowth_times = []
    for s in SUPPORTS:
        a = time_run(APRIORI, s)
        f = time_run(FPGROWTH, s)
        apriori_times.append(a)
        fpgrowth_times.append(f)
        print(f"support={s:>3}%  apriori={a:.4f}s  fpgrowth={f:.4f}s")

    plt.figure(figsize=(8, 5))
    plt.plot(SUPPORTS, apriori_times, marker="o", label="Apriori")
    plt.plot(SUPPORTS, fpgrowth_times, marker="s", label="FP-Growth")
    plt.xlabel("Minimum support threshold (%)")
    plt.ylabel("Runtime (seconds)")
    plt.title("Apriori vs FP-Growth runtime on generated_transactions.dat")
    plt.yscale("log")
    plt.grid(True, which="both", linestyle="--", alpha=0.4)
    plt.legend()
    plt.tight_layout()
    out = os.path.join(HERE, "runtime_plot.png")
    plt.savefig(out, dpi=150)
    print(f"\nSaved plot to {out}")

    output_txt = os.path.join(HERE, "output.txt")
    write_output(APRIORI, 50, output_txt)
    print(f"Wrote frequent itemsets (apriori, s=50%) to {output_txt}")


if __name__ == "__main__":
    main()