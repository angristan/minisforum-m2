# CPU

The M2 uses an Intel Core Ultra 7 356H (Panther Lake-H, package `PTL-H484`):
16 cores in three types, no Hyper-Threading.

| Cores | Linux CPUs | Max clock | Base clock | L2 | L3 |
| --- | --- | --- | --- | --- | --- |
| 4 P-cores | cpu0–3 | 4.7 GHz | 1.9 GHz | 3 MiB each | 18 MiB, shared by cpu0–11 |
| 8 E-cores | cpu4–11 | 3.7 GHz | 1.6 GHz | 4 MiB per cluster of 4 | same |
| 4 LP E-cores | cpu12–15 | 3.3 GHz | 1.5 GHz | 4 MiB for the cluster | **none** |

The LP E-cores sit in the low-power island, outside the ring and its L3, so
they see memory with higher latency than the other cores.

Other details:

- Instruction sets: AVX2, FMA, AVX-VNNI, SHA, VAES, GFNI. No AVX-512.
- Microcode: the firmware loads `0x119`; Linux updates it to `0x11d` at boot.
- Frequency driver: `intel_pstate` in active mode, `powersave` governor,
  energy-performance preference `balance_performance` (the default).
- Idle states: C1, C1E, C6S, and C10.
- `/sys/devices/system/cpu/vulnerabilities/` reports every listed issue as
  "Not affected".

Raw: [`lscpu.txt`](../data/raw/lscpu.txt), [`lscpu-e.txt`](../data/raw/lscpu-e.txt),
[`cpuid.txt`](../data/raw/cpuid.txt), [`cpufreq.txt`](../data/raw/cpufreq.txt),
[`cpuidle.txt`](../data/raw/cpuidle.txt), [`vulnerabilities.txt`](../data/raw/vulnerabilities.txt),
[`lstopo.svg`](../data/raw/lstopo.svg).

## Speed by core type

![Single-thread speed by core type](../charts/cpu-single-thread.svg)

On 7-Zip, an E-core does 72% of a P-core's work and an LP E-core 61%. That
ranking depends on the workload. sysbench's prime test is mostly integer
division, and there the E-cores win:

| sysbench cpu, one thread pinned | Events/s |
| --- | --- |
| P-core (cpu0) | 1,245 |
| E-core (cpu4) | 1,970 |
| LP E-core (cpu12) | 1,844 |

That explains the thread-scaling chart below. The scheduler fills the P-cores
first, which is right for most code. For this loop, though, every thread past
the fourth lands on a faster core, so throughput rises faster than linearly.

![Throughput vs number of threads](../charts/cpu-thread-scaling.svg)

Raw: [`7z-st-cpu0.txt`](../data/bench/7z-st-cpu0.txt),
[`7z-st-cpu4.txt`](../data/bench/7z-st-cpu4.txt),
[`7z-st-cpu12.txt`](../data/bench/7z-st-cpu12.txt),
[`sysbench-pinned.csv`](../data/bench/sysbench-pinned.csv),
[`scaling.csv`](../data/bench/scaling.csv).

## All cores together

![Multi-thread speed by core cluster](../charts/cpu-clusters.svg)

Each cluster run alone gets the whole power budget. The three runs add up to
110,519 MIPS, but all 16 cores at once score 85,131. They share the 45 W
sustained limit, so each core runs at a lower clock.

clpeak's CPU backend measures 1.74 TFLOPS FP32 and 869 GFLOPS FP64 with AVX2
and FMA on all cores, and 131 GFLOPS FP32 on one P-core
([`clpeak.txt`](../data/bench/clpeak.txt)).

## Power limits

| | Value | Source |
| --- | --- | --- |
| Rated base power (TDP) | 25 W | MSR `0x614` (`PKG_POWER_INFO`) |
| PL1, sustained | 45 W, time window 28 s | RAPL, MSR `0x610` |
| PL2, short | 60 W | RAPL, MSR `0x610` |
| Lock bit | not set | MSR `0x610` |

The firmware has no setting for these. Linux can change them through
`/sys/class/powercap/intel-rapl:0/`. Lowering PL1 works. Raising it to 65 W
changes nothing: the package still settles at about 45 W, so another limit in
the firmware or embedded controller caps it.

### From idle to full load

![Package power and temperature](../charts/cpu-boost-trace.svg)

Starting from idle, the package draws about 61 W for 38 seconds while the
temperature climbs to 89 °C. It then drops to the 45 W limit (RAPL reads about
46.5 W) and holds 80 °C. 28 s is the time constant of a moving average, not a
timer, which is why the burst lasts longer than 28 s.

![Core clocks](../charts/cpu-boost-clocks.svg)

At the sustained limit, the P-cores run at about 3.65 GHz, the E-cores at
2.85 GHz, and the LP E-cores at about 2.65 GHz.

Raw: [`trace.csv`](../data/bench/trace.csv), [`msr.txt`](../data/raw/msr.txt),
[`powercap.txt`](../data/raw/powercap.txt).

### Power limit sweep

This test set PL1 and PL2 to the same value, ran a 60-second warm-up, then
measured 60 seconds of an all-core load.

![Throughput vs power limit](../charts/power-sweep-performance.svg)

![Temperature and clock vs power limit](../charts/power-sweep-temperature.svg)

| Limit | Throughput | Work per watt | Avg clock | Avg / max temp |
| --- | --- | --- | --- | --- |
| 15 W | 56% | 1.67× | 1.65 GHz | 49 / 50 °C |
| 20 W | 66% | 1.49× | 1.95 GHz | 55 / 56 °C |
| 25 W | 74% | 1.33× | 2.21 GHz | 59 / 60 °C |
| 30 W | 81% | 1.22× | 2.42 GHz | 65 / 66 °C |
| 35 W | 88% | 1.14× | 2.61 GHz | 70 / 71 °C |
| 40 W | 95% | 1.07× | 2.83 GHz | 78 / 79 °C |
| 45 W | 100% | 1.00× | 3.00 GHz | 81 / 82 °C |

Throughput grows roughly with the square root of power: tripling power from
15 W to 45 W gives 1.79× the work. A higher clock needs a higher voltage, and
power grows with clock × voltage², so each extra watt buys less. Temperature
grows almost linearly, about 1 °C per watt.

The last 10 W (35 → 45 W) give 12% more throughput for 11 °C more. To make
the machine quieter, cap PL1 at 25–35 W and leave PL2 at 60 W, so short jobs
still boost.

Raw: [`power-sweep.csv`](../data/bench/power-sweep.csv).

## Idle power

The CPU package draws **1.48 W** at idle (RAPL, 60-second average, headless,
SSH connected). This is the package only: it leaves out the SSD, the NICs,
the Wi-Fi card, the fan, and power-supply losses, so the draw at the wall is
higher. [LinuxLinks measured](https://www.linuxlinks.com/minisforum-m2-intel-panther-lake-mini-pc-running-linux-power-consumption/)
the whole machine at the wall.

Raw: [`idle.csv`](../data/bench/idle.csv).

## Fan

Linux sees no fan sensor and no fan control: `sensors` lists only the CPU,
NVMe, ACPI and Wi-Fi temperatures. The embedded controller drives the fan by
itself, and the firmware has no fan curve. Lowering PL1 is the only lever for
noise. Raw: [`sensors.txt`](../data/raw/sensors.txt).
