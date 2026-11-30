from __future__ import annotations

import json

import pytest

from pix_brcode.cli import main


def test_build_and_parse(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        main(
            [
                "build",
                "--key",
                "(62) 99876-5432",
                "--name",
                "Maria",
                "--city",
                "Goiânia",
                "--amount",
                "12,50",
            ]
        )
        == 0
    )
    code = capsys.readouterr().out.strip()

    assert main(["parse", code]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["chave"] == "+5562998765432"
    assert data["tipo_chave"] == "telefone"
    assert data["valor"] == "12.50"
    assert data["cidade"] == "Goiania"


def test_errors_go_to_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["parse", "nao-e-pix"]) == 1
    assert "erro:" in capsys.readouterr().err
