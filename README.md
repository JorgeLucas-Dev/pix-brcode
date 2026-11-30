# pix-brcode

[![CI](https://github.com/JorgeLucas-Dev/pix-brcode/actions/workflows/ci.yml/badge.svg)](https://github.com/JorgeLucas-Dev/pix-brcode/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Gera, lê e valida códigos **Pix copia e cola** (BR Code, padrão EMV QR Code do Banco Central) em Python, **sem dependências**.

```python
from decimal import Decimal
from pix_brcode import Pix, parse

code = Pix(
    key="52998224725",  # CPF, CNPJ, telefone, e-mail ou chave aleatória
    merchant_name="Padaria São João",
    merchant_city="Goiânia",
    amount=Decimal("15.90"),
    txid="PEDIDO123",
    description="Pão e café",
).to_brcode()
# '00020126...5802BR5916Padaria Sao Joao6007Goiania...6304XXXX'

pix = parse(code)  # valida CRC, estrutura e chave
pix.amount, pix.key_type  # (Decimal('15.90'), <KeyType.CPF: 'cpf'>)
```

O texto gerado pode ser colado em qualquer app de banco ou transformado em QR Code com a biblioteca de QR de sua preferência.

## Destaques

- **Fiel ao padrão:** reproduz **byte a byte** o exemplo do *Manual de Padrões para Iniciação do Pix* do Banco Central (testado).
- **Validação completa na leitura:** CRC16, estrutura TLV, GUI `br.gov.bcb.pix`, moeda, país, nome/cidade e a chave Pix. Cada erro vem com o motivo em português.
- **Chaves Pix:** classifica e valida CPF e CNPJ (dígitos verificadores, **inclusive o CNPJ alfanumérico** de 2026), telefone (+55), e-mail e chave aleatória; `normalize_key` converte o que a pessoa digitou (`(62) 99876-5432` → `+5562998765432`).
- **Estático e dinâmico:** código com chave e valor, ou com a URL do payload do PSP (`url=`), com ponto de iniciação de uso único.
- **Seguro na geração:** remove acentos, respeita os limites de tamanho (nome 25, cidade 15, txid 25) e recusa valores inválidos.
- Tipado (`py.typed`, mypy `--strict`), testado com pytest e **testes de propriedade (Hypothesis)**.

## Instalação

```bash
pip install git+https://github.com/JorgeLucas-Dev/pix-brcode
```

## Linha de comando

```bash
pix-brcode build --key "(62) 99876-5432" --name "Maria" --city "Goiânia" --amount 12,50
pix-brcode parse "00020126...6304ABCD"
```

`parse` mostra os campos em JSON (tipo, chave, tipo da chave, valor, recebedor, cidade, txid, descrição) ou explica por que o código é inválido.

## Como funciona

O BR Code é uma sequência de campos `ID (2) + tamanho (2) + valor`. Os principais:

| Campo | Conteúdo |
|---|---|
| `00` | versão do payload (`01`) |
| `01` | `12` quando o código é de uso único |
| `26` | conta Pix: `00` = `br.gov.bcb.pix`, `01` = chave **ou** `25` = URL, `02` = descrição |
| `52` / `53` / `58` | categoria (`0000`), moeda (`986`, real) e país (`BR`) |
| `54` | valor (opcional) |
| `59` / `60` | nome e cidade do recebedor |
| `62` | dados adicionais: `05` = txid (`***` quando não há) |
| `63` | CRC16-CCITT-FALSE de todo o texto anterior, incluindo `6304` |

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest          # testes + cobertura
ruff check .    # lint
mypy            # tipos (strict)
```

## Limitações

- Não consulta o DICT nem PSPs: validar a chave aqui confirma o **formato**, não que ela exista.
- Não gera a imagem do QR Code (para manter zero dependências); use, por exemplo, a biblioteca `qrcode`.
- Códigos dinâmicos são lidos e gerados, mas o payload JSON da URL não é baixado.

## Licença

[MIT](LICENSE)
