"""Build every chart in charts/ from the CSV files in data/bench/.

Run from the repository root: uv run scripts/make_charts.py
Charts whose input files are missing are skipped.
"""

from __future__ import annotations

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from svgchart import PALETTE, bar_chart, line_chart  # noqa: E402

BENCH = "data/bench"
OUT = "charts"


def rows(name: str) -> list[dict[str, str]] | None:
    path = os.path.join(BENCH, name)
    if not os.path.exists(path):
        print(f"skip: {path} missing")
        return None
    with open(path) as f:
        return list(csv.DictReader(f))


def col(rs: list[dict[str, str]], key: str) -> list[float]:
    return [float(r[key]) for r in rs]


def out(name: str) -> str:
    return os.path.join(OUT, name)


def power_sweep() -> None:
    rs = rows("power-sweep.csv")
    if not rs:
        return
    limit = col(rs, "limit_w")
    ops = col(rs, "ops_s")
    top = ops[-1]
    sub = "stress-ng matrixprod on all 16 cores, 60 s warm-up then 60 s measured, PL1 = PL2 = limit"
    line_chart(
        out("power-sweep-performance.svg"),
        "Sustained all-core throughput vs package power limit",
        limit,
        {"Throughput (% of 45 W)": [o / top * 100 for o in ops]},
        "Package power limit (W)",
        "% of 45 W throughput",
        subtitle=sub,
        y2={"Work per watt (relative to 45 W)": [(o / l) / (top / limit[-1]) for o, l in zip(ops, limit)]},
        y2label="× work per watt",
    )
    line_chart(
        out("power-sweep-temperature.svg"),
        "CPU package temperature and clock vs power limit",
        limit,
        {"Average temperature (°C)": col(rs, "temp_avg_c"), "Maximum temperature (°C)": col(rs, "temp_max_c")},
        "Package power limit (W)",
        "°C",
        subtitle=sub,
        ymin=None,
        y2={"Average core clock (MHz)": col(rs, "mhz_avg")},
        y2label="MHz",
    )


def sevenzip_rating(name: str) -> float | None:
    path = os.path.join(BENCH, name)
    if not os.path.exists(path):
        return None
    for line in open(path):
        if line.startswith("Tot:"):
            return float(line.split()[-1])
    return None


def cpu() -> None:
    st = [("P-core (cpu0)", "7z-st-cpu0.txt"), ("E-core (cpu4)", "7z-st-cpu4.txt"), ("LP E-core (cpu12)", "7z-st-cpu12.txt")]
    vals = [(label, sevenzip_rating(f)) for label, f in st]
    if all(v for _, v in vals):
        bar_chart(
            out("cpu-single-thread.svg"),
            "Single-thread speed by core type",
            vals,
            "MIPS",
            subtitle="7-Zip 26.04 benchmark, one thread pinned with taskset, default power limits",
            colors=[PALETTE[0], PALETTE[2], PALETTE[3]],
        )
    cl = [("4 P-cores (cpu0-3)", "7z-cluster-0-3.txt"), ("8 E-cores (cpu4-11)", "7z-cluster-4-11.txt"), ("4 LP E-cores (cpu12-15)", "7z-cluster-12-15.txt")]
    cvals = [(label, sevenzip_rating(f)) for label, f in cl]
    allv = sevenzip_rating("7z-mt.txt")
    if all(v for _, v in cvals) and allv:
        bar_chart(
            out("cpu-clusters.svg"),
            "Multi-thread speed by core cluster",
            cvals + [("", 0), ("Sum of the three runs", sum(v for _, v in cvals)), ("All 16 cores at once", allv)],
            "MIPS",
            subtitle="7-Zip 26.04 benchmark, each cluster alone, then all cores together (45 W sustained limit)",
            colors=[PALETTE[0], PALETTE[2], PALETTE[3], None, "#9ca3af", PALETTE[1]],
            note="Each cluster alone gets the whole power budget. Together they share 45 W, so the total is lower than the sum.",
        )
    rs = rows("scaling.csv")
    if rs:
        th = col(rs, "threads")
        ev = col(rs, "events_s")
        line_chart(
            out("cpu-thread-scaling.svg"),
            "Throughput vs number of threads",
            th,
            {"sysbench cpu (primes up to 20000)": ev, "Linear from 1 thread": [ev[0] * t for t in th]},
            "Threads",
            "Events per second",
            subtitle="sysbench 1.0.20, 20 s per point, threads placed by the kernel scheduler",
        )
    rs = rows("trace.csv")
    if rs:
        t = col(rs, "t_s")
        drop = next(a for a, w in zip(t, col(rs, "pkg_w")) if a > 5 and w < 52)
        line_chart(
            out("cpu-boost-trace.svg"),
            "Package power and temperature from idle into a 3-minute all-core load",
            t,
            {"Package power (W)": col(rs, "pkg_w")},
            "Seconds",
            "Watts",
            subtitle="stress-ng matrixprod on 16 cores, 1 s samples from RAPL and coretemp",
            y2={"CPU package temperature (°C)": col(rs, "temp_c")},
            y2label="°C",
            markers=False,
            xticks=[0, 30, 60, 90, 120, 150, 180],
            annotations=[(drop, f"PL2 (60 W) → PL1 (45 W) after {drop:.0f} s")],
        )
        line_chart(
            out("cpu-boost-clocks.svg"),
            "Core clocks during the same load",
            t,
            {"P-core cpu0": col(rs, "mhz_p"), "E-core cpu4": col(rs, "mhz_e"), "LP E-core cpu12": col(rs, "mhz_lpe")},
            "Seconds",
            "MHz",
            subtitle="scaling_cur_freq, 1 s samples",
            markers=False,
            xticks=[0, 30, 60, 90, 120, 150, 180],
        )


def fio(name: str) -> dict | None:
    """Summary of one fio JSON result: MB/s, IOPS, mean and p99 latency in µs."""
    path = os.path.join(BENCH, f"fio-{name}.json")
    if not os.path.exists(path):
        return None
    import json

    text = open(path).read()
    job = json.loads(text[text.index("{"):])["jobs"][0]
    side = job["write"] if job["write"]["io_bytes"] > job["read"]["io_bytes"] else job["read"]
    clat = side["clat_ns"]
    return {
        "mbs": side["bw_bytes"] / 1e6,
        "iops": side["iops"],
        "lat_us": clat["mean"] / 1000,
        "p99_us": clat.get("percentile", {}).get("99.000000", 0) / 1000,
    }


def storage() -> None:
    configs = [("LUKS, default", "luks"), ("LUKS, no work queues", "nowq"), ("Raw device", "raw2")]
    items: list[tuple[str, float]] = []
    colors: list[str | None] = []
    for test, label in [("seqread", "Sequential read"), ("seqwrite", "Sequential write")]:
        for (cname, prefix), color in zip(configs, PALETTE):
            r = fio(f"{prefix}-{test}")
            if r:
                items.append((f"{label}, {cname}", r["mbs"]))
                colors.append(color)
        items.append(("", 0))
        colors.append(None)
    if items:
        bar_chart(
            out("ssd-sequential.svg"),
            "SSD sequential throughput (1 MiB blocks, queue depth 32)",
            items[:-1],
            "MB/s",
            subtitle="fio 3.42, io_uring, O_DIRECT, 30 s per test, inside the SLC cache",
            colors=colors[:-1],
            note="Raw device: read-only, over the blocks that held the test file. Writes go through LUKS only.",
        )
    items, colors = [], []
    for test, label in [
        ("randread-qd1", "4K random read, QD1"),
        ("randread-qd32x4", "4K random read, 4×QD32"),
        ("randwrite-qd1", "4K random write, QD1"),
        ("randwrite-qd32x4", "4K random write, 4×QD32"),
    ]:
        for (cname, prefix), color in zip(configs, PALETTE):
            r = fio(f"{prefix}-{test}")
            if r:
                items.append((f"{label}, {cname}", r["iops"] / 1000))
                colors.append(color)
        items.append(("", 0))
        colors.append(None)
    if items:
        bar_chart(
            out("ssd-random-iops.svg"),
            "SSD 4K random I/O",
            items[:-1],
            "k IOPS",
            subtitle="fio 3.42, io_uring, O_DIRECT, 16 GiB file, 30 s per test",
            colors=colors[:-1],
        )
    items, colors = [], []
    for test, label in [("randread-qd1", "4K random read"), ("randwrite-qd1", "4K random write")]:
        for (cname, prefix), color in zip(configs, PALETTE):
            r = fio(f"{prefix}-{test}")
            if r:
                items.append((f"{label}, {cname}", r["lat_us"]))
                colors.append(color)
        items.append(("", 0))
        colors.append(None)
    if items:
        bar_chart(
            out("ssd-latency.svg"),
            "SSD latency at queue depth 1 (mean completion latency)",
            items[:-1],
            "µs",
            subtitle="fio 3.42, io_uring, O_DIRECT, one outstanding 4 KiB request",
            colors=colors[:-1],
        )
    path = os.path.join(BENCH, "sustained_bw.1.log")
    if os.path.exists(path):
        t, mbs = [], []
        for line in open(path):
            parts = [p.strip() for p in line.split(",")]
            t.append(float(parts[0]) / 1000)
            mbs.append(float(parts[1]) * 1024 / 1e6)
        cache_end = next(a for a, b in zip(t, mbs) if a > 3 and b < 1000)
        written = sum(b for a, b in zip(t, mbs) if a < cache_end) / 1000
        line_chart(
            out("ssd-sustained-write.svg"),
            "Sustained sequential write: the SLC cache, then QLC",
            t,
            {"Write throughput (MB/s)": mbs},
            "Seconds",
            "MB/s",
            subtitle="fio, 1 MiB blocks, QD32, through LUKS, empty drive, 1 s samples",
            markers=False,
            xticks=[0, 60, 120, 180, 240, 300, 360, 420, 480, 540, 600],
            annotations=[(cache_end, f"cache full after {cache_end:.0f} s, ~{written:.0f} GB written")],
        )


def tinymembench(name: str) -> dict[str, object] | None:
    path = os.path.join(BENCH, name)
    if not os.path.exists(path):
        return None
    text = open(path).read()
    bw = {}
    for key in ["standard memcpy", "standard memset", "C copy", "SSE2 nontemporal copy"]:
        for line in text.splitlines():
            if line.strip().startswith(key + " ") or line.strip().startswith(key + "\t") or line.strip().split(":")[0].strip() == key:
                bw[key] = float(line.split(":")[1].split("MB/s")[0])
                break
    # Two latency tables: normal pages, then huge pages.
    tables: list[dict[int, float]] = []
    current: dict[int, float] | None = None
    for line in text.splitlines():
        if "block size : single random read" in line:
            current = {}
            tables.append(current)
        elif current is not None and ":" in line and line.strip().split(":")[0].strip().isdigit():
            size = int(line.split(":")[0])
            current[size] = float(line.split(":")[1].split("ns")[0])
    return {"bw": bw, "lat": tables}


def memory() -> None:
    p = tinymembench("tinymembench-pcore.txt")
    e = tinymembench("tinymembench-ecore.txt")
    if p and e:
        items = []
        colors = []
        for key, label in [("standard memcpy", "memcpy"), ("standard memset", "memset"), ("SSE2 nontemporal copy", "SSE2 non-temporal copy")]:
            items += [(f"{label}, P-core", p["bw"][key] / 1000), (f"{label}, E-core", e["bw"][key] / 1000), ("", 0)]
            colors += [PALETTE[0], PALETTE[2], None]
        bar_chart(
            out("memory-single-thread-bandwidth.svg"),
            "Single-thread memory bandwidth",
            items[:-1],
            "GB/s",
            subtitle="tinymembench, one thread pinned to cpu0 (P) or cpu4 (E), DDR5-5600 single channel",
            colors=colors[:-1],
        )
        sizes = sorted(s for s in p["lat"][0] if s >= 65536)
        line_chart(
            out("memory-latency.svg"),
            "Memory latency by working-set size",
            sizes,
            {
                "P-core, 4 KiB pages": [p["lat"][0][s] for s in sizes],
                "P-core, huge pages": [p["lat"][1][s] for s in sizes],
                "E-core, 4 KiB pages": [e["lat"][0][s] for s in sizes],
            },
            "Working-set size",
            "Extra latency over an L1 hit (ns)",
            subtitle="tinymembench single random read; L2 is 3 MiB per P-core, L3 is 18 MiB",
            logx=True,
            xticklabels=[f"{s // 1024} KiB" if s < 1048576 else f"{s // 1048576} MiB" for s in sizes],
            xticks=sizes,
        )
    streams = []
    for n in [1, 2, 4, 8, 16]:
        path = os.path.join(BENCH, f"stream64-{n}.txt")
        if os.path.exists(path):
            import re

            text = open(path).read()
            ms = re.findall(r"memory rate: ([0-9.]+) MB read/sec, ([0-9.]+) MB write/sec", text)
            if ms:
                streams.append((n, sum(float(a) for a, _ in ms) / 1000, sum(float(b) for _, b in ms) / 1000))
    if streams:
        line_chart(
            out("memory-stream-bandwidth.svg"),
            "DRAM bandwidth vs number of threads",
            [s[0] for s in streams],
            {"Read + write (GB/s)": [s[1] + s[2] for s in streams], "Read (GB/s)": [s[1] for s in streams], "Write (GB/s)": [s[2] for s in streams]},
            "stress-ng stream instances",
            "GB/s",
            subtitle="stress-ng --stream, 3 × 64 MiB arrays per instance, 20 s per point; one DDR5-5600 channel peaks at 44.8 GB/s",
        )


def network() -> None:
    rs = rows("network.csv")
    if not rs:
        return
    items: list[tuple[str, float]] = []
    colors: list[str | None] = []
    for r in rs:
        items.append((f"{r['test']}, {r['direction']}", float(r["gbit_s"])))
        colors.append(PALETTE[0] if r["direction"].startswith("into") else PALETTE[2])
    bar_chart(
        out("network-throughput.svg"),
        "2.5 GbE throughput (RTL8125, first port)",
        items,
        "Gbit/s",
        subtitle="iperf3 3.21, 20 s per test, against a second 2.5 GbE host through one switch, MTU 1500",
        colors=colors,
        note="2.5 GbE carries at most about 2.37 Gbit/s of TCP payload at MTU 1500, so every test is at line rate.",
    )


def clpeak_values() -> dict[str, float]:
    """Best value per clpeak GPU section, in G-units (GFLOPS, GOPS or GB/s)."""
    path = os.path.join(BENCH, "clpeak.txt")
    if not os.path.exists(path):
        return {}
    scale = {"G": 1.0, "T": 1000.0, "M": 0.001}
    best: dict[str, float] = {}
    section = None
    for line in open(path):
        if line.startswith("Backend: CPU"):
            break
        s = line.strip()
        if not s:
            continue
        if ":" not in s:
            section = s
            continue
        if section is None:
            continue
        value = s.split(":", 1)[1].split()
        if len(value) < 2 or value[1][0] not in scale:
            continue
        v = float(value[0]) * scale[value[1][0]]
        best[section] = max(best.get(section, 0.0), v)
    return best


def gpu() -> None:
    v = clpeak_values()
    if not v:
        return
    compute = [
        ("FP64", "Double-precision compute"),
        ("INT32", "Integer compute"),
        ("FP32", "Single-precision compute"),
        ("FP16 × FP16 + FP32", "Mixed-precision compute fp16xfp16+fp32"),
        ("FP16", "Half-precision compute"),
        ("INT16", "Integer short (16bit) compute"),
        ("INT8", "Integer char (8bit) compute"),
        ("INT8 dot product (DP4A)", "INT8 dot-product compute"),
    ]
    bar_chart(
        out("gpu-compute.svg"),
        "Integrated GPU peak compute (Xe3, 4 Xe cores, 2.45 GHz)",
        [(label, v[key] / 1000) for label, key in compute if key in v],
        "TFLOPS / TOPS",
        subtitle="clpeak, OpenCL, Intel compute runtime 26.40; best vector width per data type",
        colors=[PALETTE[4]] * len(compute),
    )
    mem = [
        ("Global memory (DRAM)", "Global memory bandwidth"),
        ("Image memory", "Image memory bandwidth"),
        ("Local memory (shared L1)", "Local memory bandwidth"),
    ]
    bar_chart(
        out("gpu-memory.svg"),
        "Integrated GPU memory bandwidth",
        [(label, v[key]) for label, key in mem if key in v] + [("Host to device, pinned", 17.4), ("Device to host, pinned", 17.2)],
        "GB/s",
        subtitle="clpeak, OpenCL; the GPU shares the single DDR5-5600 channel (44.8 GB/s peak) with the CPU",
        colors=[PALETTE[4]] * 5,
    )


def llm() -> None:
    rs = rows("llama-power.csv")
    runs = []
    for size, name in [("3B", "Llama-3.2-3B-Instruct-Q4_K_M"), ("8B", "Meta-Llama-3.1-8B-Instruct-Q4_K_M")]:
        for mode in ["cpu", "gpu"]:
            r = rows(f"llama-{name}-{mode}.csv")
            if not r:
                continue
            pp = next(float(x["avg_ts"]) for x in r if x["n_prompt"] != "0")
            tg = next(float(x["avg_ts"]) for x in r if x["n_gen"] != "0")
            runs.append((size, mode, pp, tg))
    if not runs:
        return
    label = {"cpu": "CPU, 16 threads", "gpu": "GPU, Vulkan"}
    color = {"cpu": PALETTE[0], "gpu": PALETTE[4]}
    for idx, (test, title, fname) in enumerate(
        [
            ("pp", "LLM prompt processing (512 tokens)", "llm-prompt.svg"),
            ("tg", "LLM token generation (128 tokens)", "llm-generation.svg"),
        ]
    ):
        items: list[tuple[str, float]] = []
        colors: list[str | None] = []
        for size in ["3B", "8B"]:
            for size_, mode, pp, tg in runs:
                if size_ == size:
                    items.append((f"Llama {size} Q4_K_M, {label[mode]}", pp if test == "pp" else tg))
                    colors.append(color[mode])
            items.append(("", 0))
            colors.append(None)
        bar_chart(
            out(fname),
            title,
            items[:-1],
            "tok/s",
            subtitle="llama.cpp llama-bench (b1b770d, Vulkan build), Q4_K_M GGUF, default power limits",
            colors=colors[:-1],
            note=None
            if test == "pp"
            else "Generation reads the whole model for each token. 8.8 tok/s × 4.9 GB ≈ 43 GB/s, the full single DDR5 channel.",
        )
    if rs:
        items, colors = [], []
        for r in rs:
            test = "prompt" if r["test"] == "pp" else "generation"
            items.append((f"8B {test}, {label[r['mode']]}", float(r["tok_s"]) / float(r["pkg_w"])))
            colors.append(color[r["mode"]])
        bar_chart(
            out("llm-efficiency.svg"),
            "LLM energy efficiency (Llama 3.1 8B Q4_K_M)",
            items,
            "tok/J",
            subtitle="Package power from RAPL, averaged over each llama-bench run; wall power is higher",
            colors=colors,
            note="Package watts: CPU 53.8 (prompt) and 28.4 (generation); GPU 21.0 and 15.5.",
        )


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    power_sweep()
    cpu()
    storage()
    memory()
    network()
    gpu()
    llm()


if __name__ == "__main__":
    main()
