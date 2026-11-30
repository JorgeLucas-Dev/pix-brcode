"""Command line: ``pix-brcode parse CODE`` and ``pix-brcode build ...``."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation

from .brcode import Pix, parse
from .errors import BRCodeError
from .keys import normalize_key


def _amount(text: str) -> Decimal:
    try:
        return Decimal(text.replace(",", "."))
    except InvalidOperation as e:
        raise argparse.ArgumentTypeError(f"valor inválido: {text!r}") from e


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="pix-brcode", description="Pix copia e cola (BR Code)")
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("parse", help="valida um código e mostra seus campos em JSON")
    ps.add_argument("code")

    pb = sub.add_parser("build", help="gera um código Pix estático")
    pb.add_argument(
        "--key", required=True, help="chave Pix (CPF, CNPJ, telefone, e-mail ou aleatória)"
    )
    pb.add_argument("--name", required=True, help="nome do recebedor")
    pb.add_argument("--city", required=True, help="cidade do recebedor")
    pb.add_argument("--amount", type=_amount, help="valor, ex.: 10.50")
    pb.add_argument("--txid", default="***", help="identificador da transação")
    pb.add_argument("--description", help="descrição para o pagador")

    args = p.parse_args(argv)
    try:
        if args.cmd == "parse":
            pix = parse(args.code)
            print(json.dumps(_as_dict(pix), ensure_ascii=False, indent=2))
        else:
            pix = Pix(
                key=normalize_key(args.key),
                merchant_name=args.name,
                merchant_city=args.city,
                amount=args.amount,
                txid=args.txid,
                description=args.description,
            )
            print(pix.to_brcode())
    except (BRCodeError, ValueError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


def _as_dict(pix: Pix) -> dict[str, object]:
    return {
        "tipo": "dinamico" if pix.is_dynamic else "estatico",
        "chave": pix.key,
        "tipo_chave": pix.key_type.value if pix.key_type else None,
        "url": pix.url,
        "valor": str(pix.amount) if pix.amount is not None else None,
        "recebedor": pix.merchant_name,
        "cidade": pix.merchant_city,
        "txid": pix.txid,
        "descricao": pix.description,
        "uso_unico": pix.unique,
    }


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
