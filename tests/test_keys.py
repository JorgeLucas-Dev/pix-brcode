from __future__ import annotations

import pytest

from pix_brcode import KeyType, classify_key, normalize_key, valid_cnpj, valid_cpf


@pytest.mark.parametrize(
    ("key", "kind"),
    [
        ("52998224725", KeyType.CPF),
        ("11222333000181", KeyType.CNPJ),
        ("12ABC34501DE35", KeyType.CNPJ),  # alphanumeric CNPJ (2026)
        ("+5562998765432", KeyType.PHONE),
        ("+551134567890", KeyType.PHONE),
        ("maria@exemplo.com.br", KeyType.EMAIL),
        ("123e4567-e12b-12d1-a456-426655440000", KeyType.EVP),
    ],
)
def test_classify_key(key: str, kind: KeyType) -> None:
    assert classify_key(key) is kind


@pytest.mark.parametrize(
    "key",
    [
        "52998224726",
        "11222333000182",
        "62998765432",
        "maria@",
        "123E4567-E12B-12D1-A456-426655440000",
        "",
    ],
)
def test_invalid_keys(key: str) -> None:
    with pytest.raises(ValueError, match="chave Pix inválida"):
        classify_key(key)


@pytest.mark.parametrize(
    ("typed", "normalized"),
    [
        ("529.982.247-25", "52998224725"),
        ("11.222.333/0001-81", "11222333000181"),
        ("12.abc.345/01de-35", "12ABC34501DE35"),
        ("(62) 99876-5432", "+5562998765432"),
        ("+55 62 99876-5432", "+5562998765432"),
        (" Maria@Exemplo.com ", "maria@exemplo.com"),
        ("123E4567-E12B-12D1-A456-426655440000", "123e4567-e12b-12d1-a456-426655440000"),
    ],
)
def test_normalize_key(typed: str, normalized: str) -> None:
    assert normalize_key(typed) == normalized
    classify_key(normalized)


def test_document_validators() -> None:
    assert valid_cpf("11144477735")
    assert not valid_cpf("11111111111")
    assert valid_cnpj("12abc34501de35")
    assert not valid_cnpj("00000000000000")
    assert not valid_cnpj("12ABC34501DE3A")
