# GPU, NPU and local LLMs

## GPU

| | Value |
| --- | --- |
| Device | Intel Graphics, PCI ID `8086:b0a0` (Vulkan name "Intel(R) Graphics (PTL)") |
| Architecture | Xe3, graphics IP 30.01, media IP 30.00 |
| Size | 4 Xe cores, 32 compute units in OpenCL |
| Clock | 100 MHz (RPn) to 2.45 GHz (RP0); efficient point 550 MHz |
| Memory | shared system RAM, one DDR5-5600 channel |
| Linux driver | `xe` (not `i915`) |
| Firmware | GuC 70.83.0, HuC 10.3.3, DMC 2.36, GSC 105.0.2.1397 |
| Engines enabled | render `rcs0`, copy `bcs0` `bcs8`, compute `ccs0`, video `vcs0`, video enhance `vecs0`, GSC `gsccs0` |
| SR-IOV | the GPU is a physical function and can expose virtual GPUs |

The larger Panther Lake parts have 12 Xe cores. This chip has the 4-core
version, and the driver shows the matching engines as fused off
(`ccs1`–`ccs3`, `vcs1`–`vcs7`, `vecs1`–`vecs3`).

Raw: [`gpu-info.txt`](../data/raw/gpu-info.txt), [`gpu-uc.txt`](../data/raw/gpu-uc.txt),
[`gpu-freq.txt`](../data/raw/gpu-freq.txt), [`gpu-ids.txt`](../data/raw/gpu-ids.txt),
[`clinfo.txt`](../data/bench/clinfo.txt), [`vulkaninfo.txt`](../data/bench/vulkaninfo.txt).

### Peak compute

![GPU peak compute](../charts/gpu-compute.svg)

Measured with [clpeak](https://github.com/krrishnarraj/clpeak) through
OpenCL (Intel compute runtime 26.40):

| Data type | Peak |
| --- | --- |
| FP64 | 156 GFLOPS (1/16 of FP32) |
| FP32 | 2.49 TFLOPS |
| FP16 | 4.90 TFLOPS |
| FP16 multiply, FP32 accumulate | 2.44 TFLOPS |
| INT32 | 830 GOPS |
| INT16 / INT8 | 4.7 TOPS |
| INT8 dot product | 9.66 TOPS |

For comparison, the 16 CPU cores reach 1.74 TFLOPS FP32 in the same tool. The
GPU is faster for FP32 and much faster for FP16 and INT8. For FP64, the CPU
wins by a wide margin: 869 GFLOPS against 156.

clpeak does not use the XMX matrix units. Libraries such as oneDNN do, so
matrix-heavy AI code can go faster than these numbers.

### Memory

![GPU memory bandwidth](../charts/gpu-memory.svg)

The GPU reads DRAM at 42.2 GB/s, 94% of the 44.8 GB/s theoretical peak and
more than the CPU cores reach (39.9 GB/s). Its local memory runs at about
1 TB/s. Copies between host and device memory reach 17.4 GB/s even though both
sit in the same RAM. A kernel launch takes 2.1 µs to dispatch and 20.8 µs for
a full round trip.

Raw: [`clpeak.txt`](../data/bench/clpeak.txt).

## NPU

| | Value |
| --- | --- |
| Device | Intel NPU 5 ("NPU50xx"), PCI ID `8086:b03e`, `00:0b.0` |
| Linux driver | `intel_vpu` (in-tree, exposed as `/dev/accel/accel0`) |
| Firmware | `intel/vpu/vpu_50xx_v1.bin` |
| Max clock | 2,050 MHz |
| Scheduling | hardware scheduler |
| Idle state | PCI D3hot, 0 MHz |

The kernel driver loads and the device sits idle in its lowest power state.
`sysfs` exposes the clock, a busy-time counter (`npu_busy_time_us`) and memory
use.

To run a model on it you need three user-space pieces: the Level Zero loader,
Intel's NPU user-mode driver ([`intel-npu-driver`](https://github.com/intel/linux-npu-driver)),
and a framework with an NPU backend, in practice OpenVINO. The NPU was not
benchmarked here: the OpenVINO 2026.4.0 build used (from nixpkgs) includes only
the CPU plugin, so `openvino.Core().available_devices` returns `['CPU']`.
Intel's own OpenVINO release includes the NPU plugin.

LinuxLinks [tested the M2's NPU](https://www.linuxlinks.com/minisforum-m2-panther-lake-mini-pc-npu/)
under Linux with Intel's own packages.

Raw: [`npu-sysfs.txt`](../data/raw/npu-sysfs.txt), [`dmesg.txt`](../data/raw/dmesg.txt).

## Local LLMs with llama.cpp

Two models, both 4-bit (`Q4_K_M` GGUF), run with `llama-bench` from nixpkgs
`llama-cpp-vulkan` (build `b1b770d`). The CPU runs used `-ngl 0 -dev none
-t 16`; the GPU runs offloaded every layer to Vulkan (`-ngl 99`). Each result
is the mean of three runs at the default power limits.

![LLM prompt processing](../charts/llm-prompt.svg)

![LLM token generation](../charts/llm-generation.svg)

| Model | Size | CPU prompt | CPU generation | GPU prompt | GPU generation |
| --- | --- | --- | --- | --- | --- |
| Llama 3.2 3B | 2.0 GB | 164 tok/s | 17.2 tok/s | 998 tok/s | 19.1 tok/s |
| Llama 3.1 8B | 4.9 GB | 69 tok/s | 8.0 tok/s | 436 tok/s | 8.8 tok/s |

**Prompt processing is limited by compute**, so the GPU is six times faster
than the CPU.

**Token generation is limited by memory bandwidth.** Each new token reads
every weight once: 8.8 tokens/s × 4.9 GB ≈ 43 GB/s, the whole DDR5 channel. The
GPU and the CPU both hit that wall, so they differ by only 10%. A second
memory module would give two channels and should roughly double generation
speed.

For chat, 8 tok/s from an 8B model is usable but slow; a 3B model at 19 tok/s
feels fluid. A 14B model (about 9 GB at Q4_K_M) fits in RAM but would
generate at about 4–5 tok/s.

### Power

![LLM energy efficiency](../charts/llm-efficiency.svg)

Package power from RAPL, averaged over each `llama-bench` run (Llama 3.1 8B).
The package includes the CPU cores, the GPU and the memory controller.

| | Package power | Speed | Tokens per joule |
| --- | --- | --- | --- |
| CPU, prompt | 53.8 W | 69 tok/s | 1.28 |
| CPU, generation | 28.4 W | 8.0 tok/s | 0.28 |
| GPU, prompt | 21.0 W | 438 tok/s | 20.9 |
| GPU, generation | 15.5 W | 8.8 tok/s | 0.56 |

The GPU processes prompts 16 times more efficiently than the CPU and generates
tokens twice as efficiently, at about half the power. Use the GPU.

Raw: `llama-*.csv` and `llama-*.err` in [`data/bench/`](../data/bench/),
[`llama-power.csv`](../data/bench/llama-power.csv).
