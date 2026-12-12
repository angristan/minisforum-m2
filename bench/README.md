# Benchmark scripts

These are the scripts that produced [`data/bench/`](../data/bench/). They ran on
the M2 over SSH, as root where they change power limits or read the raw disk.
They call tools by their Nix store paths; on another system, replace those
with the tools on your `PATH`.

| Script | Produces |
| --- | --- |
| `cpu-bench.sh` | idle power, 7-Zip per core type and cluster, sysbench scaling, boost trace |
| `sweep.sh` | power-limit sweep (sets PL1 = PL2 from 15 to 45 W) |
| `mem-ssd-bench.sh` | tinymembench, stress-ng stream, fio through LUKS, sustained write |
| `extra-bench.sh` | fio with dm-crypt work queues disabled, set beforehand with `cryptsetup refresh --perf-no_read_workqueue --perf-no_write_workqueue <name>` |
| `raw2.sh` | read-only fio on the raw NVMe device at the test file's offset |
| `llm-bench.sh` | llama.cpp CPU vs Vulkan GPU, two models |
| `llmpower.sh` | package power per llama.cpp test |

`sweep.sh` changes the RAPL power limits and restores 45 W / 60 W when it
exits. `cryptsetup refresh` changes last until the next reboot.
