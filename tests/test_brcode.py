from __future__ import annotations

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from pix_brcode import BRCodeError, KeyType, Pix, crc16, parse

# Example from the Banco Central "Manual de Padrões para Iniciação do Pix".
BCB_EXAMPLE = (
    "00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-426655440000"
    "5204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D"
)


def test_crc_reference_value() -> None:
    # Standard check value for CRC-16/CCITT-FALSE.
    assert crc16("123456789") == "29B1"


def test_reproduces_banco_central_example() -> None:
    pix = Pix(
        key="123e4567-e12b-12d1-a456-426655440000",
        merchant_name="Fulano de Tal",
        merchant_city="BRASILIA",
    )
    assert pix.to_brcode() == BCB_EXAMPLE


def test_parses_banco_central_example() -> None:
    pix = parse(BCB_EXAMPLE)
    assert pix.key_type is KeyType.EVP
    assert pix.merchant_name == "Fulano de Tal"
    assert pix.amount is None
    assert pix.txid == "***"
    assert not pix.is_dynamic


def test_full_static_code_roundtrip() -> None:
    pix = Pix(
        key="52998224725",
        merchant_name="Padaria São João",
        merchant_city="Goiânia",
        amount=Decimal("15.9"),
        txid="PEDIDO123",
        description="Pão e café",
        unique=True,
    )
    code = pix.to_brcode()
    assert "540515.90" in code  # field 54, length 05
    assert "Padaria Sao Joao" in code  # accents removed
    back = parse(code)
    assert back.key == "52998224725"
    assert back.key_type is KeyType.CPF
    assert back.amount == Decimal("15.90")
    assert back.merchant_city == "Goiania"
    assert back.txid == "PEDIDO123"
    assert back.description == "Pao e cafe"
    assert back.unique


def test_dynamic_code() -> None:
    pix = Pix(
        merchant_name="Loja", merchant_city="Sao Paulo", url="https://pix.example.com/qr/v2/abc123"
    )
    code = pix.to_brcode()
    assert code.startswith("000201010212")  # field 01 = "12": dynamic codes are single use
    back = parse(code)
    assert back.is_dynamic
    assert back.url == "https://pix.example.com/qr/v2/abc123"
    assert back.key is None


def test_long_name_and_city_are_truncated() -> None:
    code = Pix(key="52998224725", merchant_name="N" * 40, merchant_city="C" * 40).to_brcode()
    back = parse(code)
    assert len(back.merchant_name) == 25
    assert len(back.merchant_city) == 15


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"key": "123"}, "chave Pix inválida"),
        ({"key": None}, "exatamente um"),
        ({"key": "52998224725", "url": "x"}, "exatamente um"),
        ({"key": "52998224725", "amount": Decimal("0")}, "maior que zero"),
        ({"key": "52998224725", "txid": "com espaço"}, "txid"),
        ({"key": "52998224725", "merchant_name": "  "}, "obrigatórios"),
    ],
)
def test_build_errors(kwargs: dict[str, object], message: str) -> None:
    base: dict[str, object] = {"merchant_name": "Loja", "merchant_city": "Goiania"}
    with pytest.raises((BRCodeError, ValueError), match=message):
        Pix(**{**base, **kwargs}).to_brcode()  # type: ignore[arg-type]


def test_rejects_wrong_crc() -> None:
    bad = BCB_EXAMPLE[:-4] + "0000"
    with pytest.raises(BRCodeError, match="CRC inválido"):
        parse(bad)


def test_rejects_non_pix_code() -> None:
    body = BCB_EXAMPLE[:-8].replace("br.gov.bcb.pix", "br.com.outro.x") + "6304"
    with pytest.raises(BRCodeError, match="não é um código Pix"):
        parse(body + crc16(body))


def test_rejects_truncated_code() -> None:
    body = "000201265800" + "6304"
    with pytest.raises(BRCodeError, match=r"truncado|cabeçalho"):
        parse(body + crc16(body))


def test_crc_is_case_insensitive_on_input() -> None:
    code = Pix(key="52998224725", merchant_name="A", merchant_city="B").to_brcode()
    assert parse(code[:-4] + code[-4:].lower()).key == "52998224725"


@given(
    name=st.text(min_size=1, max_size=40).filter(
        lambda s: any(c.isalnum() and c.isascii() for c in s)
    ),
    cents=st.integers(min_value=1, max_value=10**10),
    txid=st.from_regex(r"[A-Za-z0-9]{1,25}", fullmatch=True),
)
def test_roundtrip_property(name: str, cents: int, txid: str) -> None:
    amount = Decimal(cents) / 100
    pix = Pix(
        key="+5562998765432", merchant_name=name, merchant_city="Goiania", amount=amount, txid=txid
    )
    back = parse(pix.to_brcode())
    assert back.amount == amount
    assert back.txid == txid
    assert back.key_type is KeyType.PHONE
