"""Minimal EMV MPM TLV encoding: two-digit id, two-digit length, value."""

from __future__ import annotations

from .errors import BRCodeError


def tlv(field_id: str, value: str) -> str:
    """Encode one field. Raises BRCodeError if the value is longer than 99 characters."""
    if len(value) > 99:
        raise BRCodeError(f"campo {field_id} excede 99 caracteres ({len(value)})")
    return f"{field_id}{len(value):02d}{value}"


def parse_tlv(data: str) -> dict[str, str]:
    """Parse a sequence of TLV fields into an ordered dict of id -> value."""
    fields: dict[str, str] = {}
    pos = 0
    while pos < len(data):
        header = data[pos : pos + 4]
        if len(header) < 4 or not header.isdigit():
            raise BRCodeError(f"cabeçalho de campo inválido na posição {pos}: {header!r}")
        field_id, length = header[:2], int(header[2:])
        value = data[pos + 4 : pos + 4 + length]
        if len(value) != length:
            raise BRCodeError(f"campo {field_id} truncado: esperado {length}, veio {len(value)}")
        if field_id in fields:
            raise BRCodeError(f"campo {field_id} repetido")
        fields[field_id] = value
        pos += 4 + length
    return fields
