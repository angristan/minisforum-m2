"""Remove machine identifiers from data/ and bench/, in place.

Replaces serial numbers, MAC addresses, machine-specific UUIDs, IP addresses,
NVMe EUI-64/NGUID values, and the Secure Boot owner GUID. Standard GUIDs
(EFI variable vendors, MEI clients) stay, because they identify interfaces,
not this machine. Run from the repository root: uv run scripts/redact.py
"""

from __future__ import annotations

import pathlib
import re

RAW = pathlib.Path("data/raw")
ROOTS = [pathlib.Path("data"), pathlib.Path("bench")]

# Interface GUIDs that are the same on every machine.
KEEP_GUIDS = {
    "00000000-0000-0000-0000-000000000000",
    "8be4df61-93ca-11d2-aa0d-00e098032b8c",  # EFI global variables
    "d719b2cb-3d3a-4596-a3bc-dad00e67656f",  # EFI image security database
    "4a67b082-0a4c-41cf-b6c7-440b29bb8c4f",  # systemd-boot loader interface
    "8cf2644b-4b0b-428f-9387-6d876050dc67",  # systemd hibernate location
    "0f73db04-97ab-4125-b893-e904ad0d5464",  # Intel MEI GSC proxy client
}

PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # MAC addresses and PCIe device serial numbers.
    (re.compile(r"\b([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b"), "xx:xx:xx:xx:xx:xx"),
    (re.compile(r"(Device Serial Number) [0-9a-fA-F-]+"), r"\1 [REDACTED]"),
    # Serial numbers in dmidecode, smartctl, nvme-cli.
    (re.compile(r"(Serial Number:\s+)(?!Default string|To Be Filled By O\.E\.M\.|Not Specified)\S.*"), r"\1[REDACTED]"),
    (re.compile(r"^(sn\s+:\s+).*$", re.M), r"\1[REDACTED]"),
    (re.compile(r"^(subnqn\s+:\s+).*$", re.M), r"\1[REDACTED]"),
    (re.compile(r"^((?:eui64|nguid)\s+:\s+).*$", re.M), r"\1[REDACTED]"),
    (re.compile(r"(IEEE EUI-64:\s+).*"), r"\1[REDACTED]"),
    (re.compile(r"(Namespace 1 IEEE EUI-64:\s+).*"), r"\1[REDACTED]"),
    (re.compile(r"(Namespace 1 NGUID:\s+).*"), r"\1[REDACTED]"),
    (re.compile(r"eui\.[0-9a-fA-F]{16,32}\b"), "eui.[REDACTED]"),
    # Key IDs of this machine's own Secure Boot keys (sbctl).
    (re.compile(r"((?:Database Key|Platform Key|Key Exchange Key): )[0-9a-fA-F]+"), r"\1[REDACTED]"),
    # IP addresses.
    (
        re.compile(
            r"\b(?:192\.168(?:\.\d{1,3}){2}|10(?:\.\d{1,3}){3}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}"
            r"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])(?:\.\d{1,3}){2})\b"
        ),
        "x.x.x.x",
    ),
    # Home directory and user name.
    (re.compile(r"/home/[a-z0-9_-]+"), "/home/user"),
    (re.compile(r"user 1000 '[^']+'"), "user 1000 'user'"),
    (re.compile(r"\b(?:2[0-9a-fA-F]{3}|fd[0-9a-fA-F]{2}|fe80):[0-9a-fA-F:]{2,}[0-9a-fA-F]\b"), "[IPv6 REDACTED]"),
]

GUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")


def redact(text: str, extra: list[str]) -> str:
    for value in extra:
        text = text.replace(value, "[REDACTED]")
    for pattern, repl in PATTERNS:
        text = pattern.sub(repl, text)
    return GUID.sub(lambda m: m.group(0) if m.group(0).lower() in KEEP_GUIDS else "[UUID REDACTED]", text)


def main() -> None:
    # Serials found in any file are removed from every file, for example the
    # SSD serial inside by-id paths and the NVMe subsystem NQN.
    extra: set[str] = set()
    for path in RAW.glob("*.txt"):
        for m in re.finditer(r"(?:Serial Number:|^sn\s+:)\s+(\S+)", path.read_text(errors="replace"), re.M):
            if m.group(1) not in {"Default", "To", "Not", "[REDACTED]", "[REMOVED]"}:
                extra.add(m.group(1))
    for path in sorted(p for root in ROOTS for p in root.rglob("*") if p.is_file()):
        if path.suffix not in {".txt", ".svg", ".json", ".csv", ".log", ".err", ".sh"}:
            continue
        before = path.read_text(errors="replace")
        after = redact(before, sorted(extra, key=len, reverse=True))
        if after != before:
            path.write_text(after)
            print(f"redacted {path}")


if __name__ == "__main__":
    main()
