"""Pix key (chave) classification and validation."""

from __future__ import annotations

import re
from enum import Enum


class KeyType(str, Enum):
    CPF = "cpf"
    CNPJ = "cnpj"
    PHONE = "telefone"
    EMAIL = "email"
    EVP = "aleatoria"  # random key (UUID)


_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
_PHONE = re.compile(r"^\+55[1-9]{2}9?\d{8}$")
_EVP = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_CNPJ = re.compile(r"^[0-9A-Z]{12}\d{2}$")


def valid_cpf(value: str) -> bool:
    d = value
    if len(d) != 11 or not d.isdigit() or d == d[0] * 11:
        return False
    for pos in (9, 10):
        total = sum(int(d[i]) * (pos + 1 - i) for i in range(pos))
        if (total * 10) % 11 % 10 != int(d[pos]):
            return False
    return True


def valid_cnpj(value: str) -> bool:
    """Validate a CNPJ, numeric or alphanumeric (Receita Federal, July 2026)."""
    c = value.upper()
    if not _CNPJ.match(c) or c == c[0] * 14:
        return False

    def dv(base: str, weights: list[int]) -> int:
        # Character value is its ASCII code minus 48: '0'..'9' -> 0..9, 'A'..'Z' -> 17..42.
        rest = sum((ord(ch) - 48) * w for ch, w in zip(base, weights, strict=True)) % 11
        return 0 if rest < 2 else 11 - rest

    w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    w2 = [6, *w1]
    return dv(c[:12], w1) == int(c[12]) and dv(c[:13], w2) == int(c[13])


def classify_key(key: str) -> KeyType:
    """Return the type of a Pix key, or raise ValueError if it is not a valid key.

    Keys must be given in the format used by the Pix directory (DICT): CPF and
    CNPJ without punctuation, phone as +55DDDNUMERO, e-mail as is, random key
    as a lower-case UUID.
    """
    if valid_cpf(key):
        return KeyType.CPF
    if valid_cnpj(key):
        return KeyType.CNPJ
    if _PHONE.match(key):
        return KeyType.PHONE
    if _EVP.match(key):
        return KeyType.EVP
    if len(key) <= 77 and _EMAIL.match(key):
        return KeyType.EMAIL
    raise ValueError(f"chave Pix inválida: {key!r}")


def normalize_key(key: str) -> str:
    """Bring a key typed by a person to the DICT format, e.g. '529.982.247-25'
    -> '52998224725', '(62) 99876-5432' -> '+5562998765432', upper-case
    e-mail -> lower-case. The result still has to pass classify_key."""
    k = key.strip()
    if "@" in k:
        return k.lower()
    if _EVP.match(k.lower()):
        return k.lower()
    compact = re.sub(r"[\s.\-/()]", "", k).upper()
    if compact.startswith("+"):
        return compact
    if compact.isdigit() and len(compact) in (10, 11) and not valid_cpf(compact):
        return "+55" + compact
    return compact
