"""CRC16 used by the BR Code (CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF)."""

from __future__ import annotations


def crc16(data: str) -> str:
    """Return the CRC of ``data`` as four upper-case hex digits."""
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f"{crc:04X}"
