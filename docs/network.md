# Network and I/O

## Wired: two 2.5 GbE ports

| | Value |
| --- | --- |
| Controllers | 2 × Realtek RTL8125 (`10ec:8125` rev `0c`, firmware `rtl8125d-2_0.0.4`) |
| Linux driver | `r8169` (in-tree) |
| PCIe link | each NIC has its own PCIe 2.0 x1 link (5 GT/s, about 4 Gbit/s usable) |
| Offloads | checksums, TSO, GSO, GRO, VLAN tags |
| Wake-on-LAN | supported (`pumbg`), off by default |

Each port has its own PCIe link, so both can run at full speed at the same
time. Bonding them would give 5 Gbit/s in total, but a single TCP flow still
tops out at 2.5 Gbit/s.

### Throughput

![2.5 GbE throughput](../charts/network-throughput.svg)

The peer was another Linux host with a 2.5 GbE port on the same switch. Each
test ran for 20 seconds with iperf3 3.21, MTU 1500, the M2 as the server.

| Test | Result |
| --- | --- |
| TCP, 1 stream, each direction | 2.35 Gbit/s, 0 retransmits |
| TCP, 4 streams, each direction | 2.35–2.36 Gbit/s |
| TCP, both directions at once | 2.35 + 2.35 Gbit/s |
| UDP at 2.4 Gbit/s into the M2 | 2.39 Gbit/s, 0.0047% loss, jitter under 0.02 ms |

At MTU 1500, Ethernet, IP and TCP headers leave at most about 2.37 Gbit/s of
payload on a 2.5 Gbit/s link. Every test reached that limit, and one TCP
stream was enough. Round-trip ping to the peer averaged 0.42 ms
(0.39–0.44 ms).

Raw: [`network.csv`](../data/bench/network.csv),
[`iperf3-server.log`](../data/bench/iperf3-server.log),
[`ethtool.txt`](../data/raw/ethtool.txt).

## Wi-Fi

| | Value |
| --- | --- |
| Card | Intel BE200 ("Gale Peak", `8086:272b`), Wi-Fi 7, 2 × 2, 320 MHz channels |
| Linux driver | `iwlwifi` |
| PCIe link | PCIe 4.0 x1 |

The Wi-Fi was not benchmarked.

Raw: [`iw-list.txt`](../data/raw/iw-list.txt).

## USB and Thunderbolt

The CPU includes the USB4 and Thunderbolt controllers (Thunderbolt DMA at
`00:0d.3`, Type-C xHCI at `00:0d.0`), plus a separate xHCI controller for the
other USB ports. The firmware hands USB4 tunnelling (USB 3, DisplayPort,
PCIe) to Linux through `_OSC`.

Raw: [`lspci-k.txt`](../data/raw/lspci-k.txt), [`lspci-tree.txt`](../data/raw/lspci-tree.txt),
[`lsusb-tree.txt`](../data/raw/lsusb-tree.txt).

## PCIe map

| Device | Address | Link |
| --- | --- | --- |
| NVMe SSD (Kingston) | `01:00.0` | PCIe 4.0 x4 (slot supports 5.0 x4) |
| 2.5 GbE port 1 | `2c:00.0` | PCIe 2.0 x1 |
| 2.5 GbE port 2 | `2d:00.0` | PCIe 2.0 x1 |
| Wi-Fi 7 (BE200) | `2e:00.0` | PCIe 4.0 x1 |
| GPU, NPU, Thunderbolt, USB, audio | `00:xx` | inside the SoC |

Raw: [`lspci-vvv.txt`](../data/raw/lspci-vvv.txt).
