"""Build and parse Pix BR Codes (EMV QR Code, "Pix copia e cola")."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from .crc import crc16
from .emv import parse_tlv, tlv
from .errors import BRCodeError
from .keys import KeyType, classify_key

PIX_GUI = "br.gov.bcb.pix"
_TXID = re.compile(r"^[A-Za-z0-9]{1,25}$")


def _ascii(text: str, limit: int) -> str:
    """Remove accents and characters outside printable ASCII, then truncate."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    plain = re.sub(r"[^\x20-\x7E]", "", plain).strip()
    return plain[:limit].strip()


@dataclass(frozen=True)
class Pix:
    """A Pix charge. Use ``to_brcode()`` to get the "copia e cola" string.

    A static code carries the key (and optionally an amount); a dynamic code
    carries the ``url`` of a payload hosted by the receiver's PSP instead.
    """

    merchant_name: str
    merchant_city: str
    key: str | None = None
    amount: Decimal | None = None
    txid: str = "***"
    description: str | None = None
    url: str | None = None
    unique: bool = False  # point of initiation 12 (single use) instead of 11

    @property
    def key_type(self) -> KeyType | None:
        return classify_key(self.key) if self.key else None

    @property
    def is_dynamic(self) -> bool:
        return self.url is not None

    def to_brcode(self) -> str:
        if (self.key is None) == (self.url is None):
            raise BRCodeError("informe exatamente um entre key (estático) e url (dinâmico)")
        if self.key is not None:
            classify_key(self.key)  # raises on an invalid key
        if self.txid != "***" and not _TXID.match(self.txid):
            raise BRCodeError("txid deve ter de 1 a 25 caracteres alfanuméricos (ou '***')")

        name = _ascii(self.merchant_name, 25)
        city = _ascii(self.merchant_city, 15)
        if not name or not city:
            raise BRCodeError("nome e cidade do recebedor são obrigatórios")

        account = tlv("00", PIX_GUI)
        if self.url is not None:
            account += tlv("25", self.url.removeprefix("https://"))
        else:
            assert self.key is not None
            account += tlv("01", self.key)
        if self.description:
            room = 99 - len(account) - 4
            desc = _ascii(self.description, room)
            if desc:
                account += tlv("02", desc)

        payload = tlv("00", "01")
        if self.unique or self.is_dynamic:
            payload += tlv("01", "12")
        payload += tlv("26", account)
        payload += tlv("52", "0000") + tlv("53", "986")
        if self.amount is not None:
            payload += tlv("54", _format_amount(self.amount))
        payload += tlv("58", "BR") + tlv("59", name) + tlv("60", city)
        payload += tlv("62", tlv("05", self.txid))
        payload += "6304"
        return payload + crc16(payload)


def _format_amount(amount: Decimal) -> str:
    if amount <= 0:
        raise BRCodeError("valor deve ser maior que zero")
    text = f"{amount.quantize(Decimal('0.01'))}"
    if len(text) > 13:
        raise BRCodeError("valor excede 13 caracteres")
    return text


def parse(code: str) -> Pix:
    """Parse and validate a Pix BR Code. Raises BRCodeError with the reason
    when the code is malformed, has a wrong CRC or is not a Pix code."""
    code = code.strip()
    if len(code) < 8 or code[-8:-4] != "6304":
        raise BRCodeError("código não termina com o campo de CRC (6304XXXX)")
    expected = crc16(code[:-4])
    if code[-4:].upper() != expected:
        raise BRCodeError(f"CRC inválido: esperado {expected}, veio {code[-4:]}")

    fields = parse_tlv(code)
    if fields.get("00") != "01":
        raise BRCodeError("Payload Format Indicator (00) deve ser '01'")
    if fields.get("53", "986") != "986":
        raise BRCodeError("moeda (53) deve ser 986 (real)")
    if fields.get("58") != "BR":
        raise BRCodeError("país (58) deve ser BR")

    account = None
    for field_id in (f"{i:02d}" for i in range(26, 52)):
        if field_id in fields:
            sub = parse_tlv(fields[field_id])
            if sub.get("00", "").lower() == PIX_GUI:
                account = sub
                break
    if account is None:
        raise BRCodeError("não é um código Pix: GUI br.gov.bcb.pix não encontrado")

    key, url = account.get("01"), account.get("25")
    if (key is None) == (url is None):
        raise BRCodeError("o código deve ter chave (01) ou URL (25), e apenas um deles")
    if key is not None:
        try:
            classify_key(key)
        except ValueError as e:
            raise BRCodeError(str(e)) from e

    amount = None
    if "54" in fields:
        try:
            amount = Decimal(fields["54"])
        except InvalidOperation as e:
            raise BRCodeError(f"valor (54) inválido: {fields['54']!r}") from e

    name, city = fields.get("59"), fields.get("60")
    if not name or not city:
        raise BRCodeError("nome (59) e cidade (60) do recebedor são obrigatórios")

    txid = parse_tlv(fields["62"]).get("05", "***") if "62" in fields else "***"
    return Pix(
        merchant_name=name,
        merchant_city=city,
        key=key,
        amount=amount,
        txid=txid,
        description=account.get("02"),
        url=f"https://{url}" if url is not None else None,
        unique=fields.get("01") == "12",
    )
