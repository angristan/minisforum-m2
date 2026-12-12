# Minisforum M2 (Core Ultra 7 356H) under Linux

Measurements and low-level details for one
[Minisforum M2](https://www.minisforum.com/) mini PC under
Linux. Every number here comes from this unit, with the
raw output in [`data/`](data/) and the scripts in [`bench/`](bench/).

## Hardware

| Part | This unit |
| --- | --- |
| CPU | Intel Core Ultra 7 356H (Panther Lake-H): 4 P-cores + 8 E-cores + 4 LP E-cores, 16 threads, up to 4.7 GHz |
| Power limits | PL1 45 W (28 s), PL2 60 W; rated base power 25 W |
| GPU | Intel Xe3, 4 Xe cores, up to 2.45 GHz, `xe` driver |
| NPU | Intel NPU 5, up to 2.05 GHz, `intel_vpu` driver |
| RAM | 1 × 32 GB DDR5-5600 SO-DIMM (Micron); second slot empty, so single channel |
| SSD | Kingston OM8TAP4 1 TB, QLC, no DRAM, PCIe 4.0 x4; second M.2 slot empty |
| Ethernet | 2 × 2.5 GbE, Realtek RTL8125 |
| Wi-Fi | Intel BE200, Wi-Fi 7 |
| Firmware | AMI Aptio `PB19V1.14` (2026-03-26) |
| TPM | Intel PTT, TPM 2.0 |

## Key findings

- **Single-channel RAM is the main bottleneck.** The one module gives
  44.8 GB/s at best; all cores together reach 39.9 GB/s. LLM token generation
  runs at the speed of memory on both the CPU and the GPU. A second module
  should roughly double it. → [memory](docs/memory.md)
- **The power limit is a good noise knob.** At 25 W instead of 45 W, the CPU
  keeps 74% of its all-core throughput and runs at 59 °C instead of 81 °C.
  The firmware offers no fan curve, and Linux sees no fan. → [CPU](docs/cpu.md)
- **The firmware caps sustained power at 45 W.** Raising PL1 in Linux does
  nothing. Boost holds about 61 W for 38 s from cold. → [CPU](docs/cpu.md)
- **E-cores can beat P-cores.** On integer division, an E-core does 58% more
  work than a P-core. On 7-Zip, it does 72% of a P-core's work.
  → [CPU](docs/cpu.md)
- **The SSD is fast until its SLC cache fills.** About 5 GB/s for the first
  ~193 GB of a long write, then 92 MB/s on average. → [storage](docs/storage.md)
- **Full-disk encryption costs little bandwidth but doubles small-read
  latency** (53 → 97 µs). Disabling dm-crypt's write work queue cuts QD1
  write latency from 47 to 13 µs. → [storage](docs/storage.md)
- **The GPU is the better LLM engine**: 6× faster prompt processing than the
  CPU, at 21 W instead of 54 W. Llama 3.1 8B generates 8.8 tok/s.
  → [GPU and NPU](docs/gpu-npu.md)
- **The NPU driver loads, but the NPU was not benchmarked**: the OpenVINO
  build used had no NPU plugin. → [GPU and NPU](docs/gpu-npu.md)
- **Both 2.5 GbE ports run at line rate**, in both directions at once, with
  one TCP stream. → [network](docs/network.md)
- **Idle package power is 1.48 W.** → [CPU](docs/cpu.md)

![Throughput vs power limit](charts/power-sweep-performance.svg)

![Package power and temperature](charts/cpu-boost-trace.svg)

![DRAM bandwidth vs threads](charts/memory-stream-bandwidth.svg)

![Sustained write](charts/ssd-sustained-write.svg)

![LLM token generation](charts/llm-generation.svg)

## Pages

- [CPU, power limits, thermals](docs/cpu.md)
- [Memory](docs/memory.md)
- [Storage and LUKS](docs/storage.md)
- [GPU, NPU and local LLMs](docs/gpu-npu.md)
- [Network and I/O](docs/network.md)
- [Firmware, boot, Secure Boot and TPM](docs/firmware.md)
- [Linux drivers and boot warnings](docs/linux.md)

## Method

- OS: NixOS 26.11, kernel 7.3.8, headless, SSH only.
- Tools from nixpkgs: 7-Zip 26.04, sysbench 1.0.20, stress-ng 0.22.02,
  tinymembench, fio 3.42, iperf3 3.21, clpeak, llama.cpp (Vulkan build).
- Power comes from the CPU package's RAPL energy counter. It covers the CPU
  cores, GPU, NPU and memory controller, but not the SSD, NICs, fan or power
  supply. Power at the wall is higher.
- Room temperature was not controlled.
- Serial numbers, MAC addresses, IP addresses, TPM keys and similar
  identifiers are replaced with `REDACTED` in the raw files.

## Caveats

- One unit, one firmware version, one RAM module. A dual-channel setup will
  change the memory, GPU and LLM results.
- Benchmarks ran on the default `powersave` governor with
  `balance_performance`, as most users would run it.
- No Geekbench or other benchmark that uploads results.

## Reproduce

```sh
uv run scripts/make_charts.py   # rebuild charts/ from data/bench/
```

The shell scripts in [`bench/`](bench/) are the ones that produced the data.
They call tools by their Nix store paths; replace those with your own.

## Other reviews

LinuxLinks ran a series on the M2 under Linux:
[BIOS](https://www.linuxlinks.com/minisforum-m2-intel-panther-lake-mini-pc-running-linux-bios/),
[power consumption](https://www.linuxlinks.com/minisforum-m2-intel-panther-lake-mini-pc-running-linux-power-consumption/),
[cores](https://www.linuxlinks.com/minisforum-m2-intel-panther-lake-mini-pc-running-linux-cores/),
[scheduling](https://www.linuxlinks.com/minisforum-m2-does-linux-schedule-panther-lake-correctly/),
[NPU](https://www.linuxlinks.com/minisforum-m2-panther-lake-mini-pc-npu/).
