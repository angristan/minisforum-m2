# Linux support

Tested on NixOS 26.11 with kernel 7.3.8. Every device works with in-tree
drivers; nothing needed an out-of-tree module.

| Device | Driver | Notes |
| --- | --- | --- |
| CPU frequency | `intel_pstate` | active mode, hybrid-aware |
| Power limits | `intel_rapl` | PL1 and PL2 writable at runtime |
| Temperatures | `coretemp`, `nvme`, `iwlwifi` | no fan sensor; `acpitz` reads a dummy −273 °C |
| GPU | `xe` | firmware from `linux-firmware` |
| NPU | `intel_vpu` | `/dev/accel/accel0` |
| 2.5 GbE × 2 | `r8169` | firmware `rtl8125d-2` |
| Wi-Fi 7 | `iwlwifi` | |
| Audio | `sof-audio-pci-intel-ptl` | needs `sof-firmware` |
| USB4 / Thunderbolt | `thunderbolt` | |
| Memory controller | `igen6_edac` | reports errors only; the RAM has no ECC |
| TPM | `tpm_crb_acpi` | Intel PTT, TPM 2.0 |

Sleep: both `s2idle` (default) and `deep` (S3) are offered. See
[firmware](firmware.md) for details.

Raw: [`lspci-k.txt`](../data/raw/lspci-k.txt), [`lsmod.txt`](../data/raw/lsmod.txt),
[`sleep-states.txt`](../data/raw/sleep-states.txt), [`sensors.txt`](../data/raw/sensors.txt).

## Boot warnings

The kernel log has a few warnings. None of them breaks anything.

| Message | Meaning |
| --- | --- |
| 29 × `ACPI Error: AE_NOT_FOUND ... \_SB_.IETM.TFN1`, `SEN2`–`SEN5`, `CHRG` | The firmware's thermal tables (Intel DTT) name a fan, sensors and a charger that the ACPI tables do not define. Linux skips them. This is why no fan appears. |
| `hpet_acpi_probe: no address or irqs in _CRS` | The firmware describes no HPET timer. Linux uses the TSC. |
| `intel-hid ... failed to enable HID power button` | The standard ACPI "Power Button" input device is still present. |
| `igen6_edac ... mapping multiple BARs` | A kernel warning about how the EDAC driver maps registers. |
| 2 × `nvme ... PCIe Bus Error: severity=Correctable ... RxErr` | See [storage](storage.md). |

Raw: [`kernel-warnings.txt`](../data/raw/kernel-warnings.txt), [`dmesg.txt`](../data/raw/dmesg.txt),
[`acpi-tables.txt`](../data/raw/acpi-tables.txt).

## Monitoring the GPU

`btop` does not show the GPU, because it does not support the `xe` driver.
`nvtop` and `intel_gpu_top` do.
