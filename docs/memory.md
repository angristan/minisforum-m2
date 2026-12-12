# Memory

The M2 has two DDR5 SO-DIMM slots. This unit shipped with one module, so the
memory runs in single-channel mode:

| | Value |
| --- | --- |
| Module | Micron (Crucial) `CT32G56C46S5`, 32 GB DDR5-5600 SO-DIMM, one rank |
| Slot used | `Controller1-ChannelA-DIMM0` |
| Slot empty | `Controller0-ChannelA-DIMM0` |
| Speed | 5600 MT/s, CL46 |
| ECC | none |
| Theoretical peak | 44.8 GB/s (5600 MT/s × 8 bytes) |
| Usable by Linux | 30.9 GiB |

A second identical module would give two channels and double the peak to
89.6 GB/s. The CPU, the GPU and the NPU share this bandwidth, and it is the
limit for LLM token generation (see [GPU and NPU](gpu-npu.md)).

Raw: [`dmidecode.txt`](../data/raw/dmidecode.txt), [`meminfo.txt`](../data/raw/meminfo.txt).

## Bandwidth with all threads

![DRAM bandwidth vs number of threads](../charts/memory-stream-bandwidth.svg)

stress-ng's `stream` test copies, scales and adds arrays of 64 MiB, far larger
than the 18 MiB L3, so every access goes to DRAM.

| Instances | Read | Write | Total | Share of 44.8 GB/s |
| --- | --- | --- | --- | --- |
| 1 | 17.8 GB/s | 11.9 GB/s | 29.7 GB/s | 66% |
| 2 | 20.6 GB/s | 13.7 GB/s | 34.3 GB/s | 77% |
| 4 | 22.1 GB/s | 14.7 GB/s | 36.8 GB/s | 82% |
| 8 | 22.6 GB/s | 15.1 GB/s | 37.7 GB/s | 84% |
| 16 | 23.9 GB/s | 15.9 GB/s | 39.9 GB/s | 89% |

One thread already gets two thirds of the channel. Four threads get most of
the rest. Real programs rarely get more than 85–90% of the theoretical peak, so
the memory controller is working as expected: the limit is the single module.

Raw: [`stream64-1.txt`](../data/bench/stream64-1.txt) …
[`stream64-16.txt`](../data/bench/stream64-16.txt).

## One thread

![Single-thread memory bandwidth](../charts/memory-single-thread-bandwidth.svg)

| tinymembench, one thread | P-core (cpu0) | E-core (cpu4) |
| --- | --- | --- |
| memcpy | 20.2 GB/s | 12.9 GB/s |
| memset | 34.6 GB/s | 23.4 GB/s |

A P-core moves about 55% more data per second than an E-core.

## Latency

![Memory latency by working-set size](../charts/memory-latency.svg)

The chart shows the extra time to read one random cache line, compared with an
L1 hit. The steps match the caches: 3 MiB of L2 per P-core and 18 MiB of
shared L3.

At 64 MiB, a random read costs:

| | Extra latency |
| --- | --- |
| P-core, 4 KiB pages | 111 ns |
| P-core, huge pages | 103.5 ns |
| E-core, 4 KiB pages | 122 ns |

Huge pages remove most TLB misses and save about 8 ns.

Raw: [`tinymembench-pcore.txt`](../data/bench/tinymembench-pcore.txt),
[`tinymembench-ecore.txt`](../data/bench/tinymembench-ecore.txt).
