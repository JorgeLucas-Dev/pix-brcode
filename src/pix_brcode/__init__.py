"""Generate, parse and validate Pix BR Codes ("Pix copia e cola")."""

from .brcode import Pix, parse
from .crc import crc16
from .errors import BRCodeError
from .keys import KeyType, classify_key, normalize_key, valid_cnpj, valid_cpf

__all__ = [
    "BRCodeError",
    "KeyType",
    "Pix",
    "classify_key",
    "crc16",
    "normalize_key",
    "parse",
    "valid_cnpj",
    "valid_cpf",
]
__version__ = "0.1.0"
