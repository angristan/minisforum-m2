# Firmware, boot, Secure Boot, and TPM

## Firmware

| | |
| --- | --- |
| Vendor | American Megatrends (Aptio) |
| Version | `PB19V1.14`, dated 2026-03-26 (BIOS release 5.39) |
| Embedded controller | release 1.6 |
| Board | `PTBNB`, made by Meigao Innovation Technology (Shenzhen) |
| SMBIOS system | Micro Computer (HK) Tech Limited `M2`, family `AI Mini`, SKU `MGPTBNB` |

Raw values: [`dmi-id.txt`](../data/raw/dmi-id.txt), [`dmidecode.txt`](../data/raw/dmidecode.txt).

### Entering setup

At power-on, `Del` and `F7` did nothing on this unit, and `F1`/`F2` worked only
sometimes. These methods work every time:

- From Linux: `systemctl reboot --firmware-setup`.
- From the preinstalled Windows: `shutdown /r /fw /t 0`.

### What setup offers, and what it doesn't

The setup has **no fan curve, power limit, or performance-mode settings**.
[LinuxLinks' walkthrough of the M2's BIOS](https://www.linuxlinks.com/minisforum-m2-intel-panther-lake-mini-pc-running-linux-bios/) shows
the same. Power limits come from the firmware defaults (45 W sustained, 60 W
short, see [CPU](cpu.md#power-limits)). Linux can lower them through RAPL. Raising
them above 45 W sustained has no effect: the platform holds about 45 W whatever
the RAPL setting.

Useful settings: Secure Boot (Security tab), power state after AC loss, and
**Save & Exit → Boot Override** for one-time boots.

### USB boot

The firmware did not list a USB stick with a hybrid ISO written raw (`dd`). A stick with a GPT layout boots: a 512 MiB FAT32 EFI system partition
holding the ISO's EFI tree, followed by a partition with the unchanged ISO.

## Boot time

The firmware takes **8.9 s** from power-on to the boot loader, as reported by
`systemd-analyze`. Raw: [`boot-time.txt`](../data/raw/boot-time.txt).

## Secure Boot

The Security tab has Standard and Custom modes, key management for PK, KEK, db
and dbx, **Reset to Setup Mode**, and **Restore Factory Keys**. Out of the box,
the firmware ships Microsoft's KEK and db certificates plus the vendor's
built-in PK, KEK and db entries.

To enroll your own keys and keep the Microsoft and vendor ones:

1. Set **Secure Boot Mode** to **Custom** and enable Secure Boot.
2. In **Key Management**, delete only the **Platform Key (PK)**. The firmware
   enters Setup Mode and keeps KEK, db and dbx.
3. Boot Linux and append your db and KEK keys, then install your PK, for
   example with `sbctl enroll-keys --partial db --append --microsoft
   --firmware-builtin`, the same for `KEK`, then `--partial PK --append`.

Avoid **Reset to Setup Mode**: it clears every key, including dbx.

After enrolling, `bootctl` reports `Secure Boot: enabled (user)`. Raw: [`sbctl.txt`](../data/raw/sbctl.txt),
[`sbctl-keys.txt`](../data/raw/sbctl-keys.txt), [`bootctl.txt`](../data/raw/bootctl.txt).

### Boot Guard

MSR `0x13A` reads `0xe000000000`. Its low bits, which report Boot Guard measured
and verified boot, are zero, so Boot Guard is not enforcing a signed firmware
image on this unit. Raw: [`msr.txt`](../data/raw/msr.txt).

## TPM

The TPM is Intel PTT, the firmware TPM in the CSME.

| | |
| --- | --- |
| Manufacturer | `INTC`, vendor string `PTL` |
| Spec | TPM 2.0, revision 1.59 |
| PCR banks | SHA-256 only, 24 PCRs |
| Firmware version | `0x02BC0015` / `0x000205CA` |

Raw: [`tpm-fixed.txt`](../data/raw/tpm-fixed.txt),
[`tpm-algs.txt`](../data/raw/tpm-algs.txt), [`tpm-pcrs.txt`](../data/raw/tpm-pcrs.txt).

## Sleep states

`/sys/power/mem_sleep` offers `s2idle` and `deep` (S3), with `s2idle` selected.
Neither was tested.
