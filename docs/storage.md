# Storage

## Hardware

| | Value |
| --- | --- |
| SSD | Kingston `OM8TAP41024K1-A00`, 1 TB, M.2 2280, firmware `P4ER3B31` |
| Flash | QLC NAND, no DRAM cache. It borrows 64 MiB of system RAM (host memory buffer). |
| Link | PCIe 4.0 x4. The slot supports PCIe 5.0 x4. |
| Sector size | 512 bytes (only LBA format offered) |
| Power states | 5.0, 3.0, 1.5 W active; 50 mW and 2.5 mW idle |
| Temperature limits | warning 86 °C, critical 90 °C |
| Free M.2 slots | one more M.2 2280 slot is empty |

`OM8TAP4` is an OEM model, sold to PC makers rather than in shops, and Kingston
does not list it on its product pages.

Linux logged two correctable PCIe receiver errors (`RxErr`) on the SSD link,
18 and 60 minutes after boot. The link layer retries such errors, so no data
was lost. A few are normal; a steady stream would point to a bad seat or
signal problem.

Raw: [`nvme-id-ctrl.txt`](../data/raw/nvme-id-ctrl.txt),
[`nvme-id-ns.txt`](../data/raw/nvme-id-ns.txt),
[`smartctl.txt`](../data/raw/smartctl.txt),
[`lspci-vvv.txt`](../data/raw/lspci-vvv.txt),
[`kernel-warnings.txt`](../data/raw/kernel-warnings.txt).

## Setup under test

The root filesystem is ext4 on LUKS2 (`aes-xts-plain64`, 512-bit key, 512-byte
sectors).

The CPU encrypts with AES-NI and VAES. `cryptsetup benchmark` gives
7.95 GB/s for the 512-bit key used here and 9.3 GB/s for a 256-bit key, so
encryption alone does not limit a PCIe 4.0 SSD.

Every test ran with fio 3.42, `io_uring` and `O_DIRECT`, 5 s ramp-up and 30 s
measured. Three setups:

- **LUKS, default**: dm-crypt with its default kernel work queues.
- **LUKS, no work queues**: dm-crypt with `no_read_workqueue` and
  `no_write_workqueue`, so it encrypts in the caller's context.
- **Raw device**: reads straight from `/dev/nvme0n1`, at the offset of the
  test file, so the data is real. Read-only, to keep the filesystem intact.

Raw: [`cryptsetup-bench.txt`](../data/bench/cryptsetup-bench.txt),
[`raw-extent.txt`](../data/bench/raw-extent.txt),
[`filefrag.txt`](../data/bench/filefrag.txt).

## Results

![Sequential throughput](../charts/ssd-sequential.svg)

![4K random IOPS](../charts/ssd-random-iops.svg)

![Latency at queue depth 1](../charts/ssd-latency.svg)

| Test | LUKS, default | LUKS, no work queues | Raw device |
| --- | --- | --- | --- |
| Sequential read, 1 MiB, QD32 | 6,076 MB/s | **3,421 MB/s** | 6,091 MB/s |
| Sequential write, 1 MiB, QD32 | 4,802 MB/s | 4,231 MB/s | – |
| 4K random read, QD1 | 9.8k IOPS, 97 µs | 11.8k IOPS, 80 µs | 17.7k IOPS, 53 µs |
| 4K random read, 4 × QD32 | 392k IOPS | 542k IOPS | 687k IOPS |
| 4K random write, QD1 | 19k IOPS, 47 µs | **43k IOPS, 13 µs** | – |
| 4K random write, 4 × QD32 | 132k IOPS | 128k IOPS | – |

What this shows:

- **LUKS costs little for large transfers.** Sequential reads through LUKS
  match the raw device.
- **LUKS nearly doubles small-read latency**: 53 µs raw, 97 µs through LUKS.
  Each read waits for the SSD, then for a kernel worker thread to decrypt it.
- **Disabling the work queues helps small I/O and hurts large reads.**
  QD1 writes drop from 47 µs to 13 µs, and random reads at high depth rise
  from 392k to 542k IOPS. But sequential reads fall from 6,076 to 3,421 MB/s,
  because decryption now runs on the one CPU that completes the I/O instead
  of spreading over all cores.
- `no_write_workqueue` alone keeps the write gains without the read loss.

Raw: `fio-luks-*.json`, `fio-nowq-*.json`, `fio-raw2-*.json` in
[`data/bench/`](../data/bench/).

## Sustained write: SLC cache, then QLC

![Sustained sequential write](../charts/ssd-sustained-write.svg)

A 250 GB sequential write on the nearly empty drive, through LUKS:

1. For 39 seconds the drive writes at about 5 GB/s into its SLC cache. It
   absorbs about 193 GB before the cache fills.
2. It then writes straight to QLC at 60–118 MB/s, 92 MB/s on average. That is
   slower than a hard disk.

The cache is dynamic: the drive uses free QLC cells as SLC, so the cache
shrinks as the drive fills. Everyday work never comes close to 193 GB in one
go, so this only matters for large copies, backups, or restoring a big
dataset. Reads are not affected.

Raw: [`fio-sustained.json`](../data/bench/fio-sustained.json),
[`sustained_bw.1.log`](../data/bench/sustained_bw.1.log).

## TRIM through LUKS

LUKS does not pass discard requests to the SSD unless the volume is opened
with `--allow-discards` (`discard` in `crypttab`). Without it, `fstrim` fails
with "the discard operation is not supported", and this QLC drive never learns
which blocks are free. It then has less room for its dynamic SLC cache.
The trade-off: TRIM lets someone reading the raw disk see which blocks are
free. The data stays encrypted.

