import pyotp
from typing import Callable

generate_hex_encoded_secret: Callable[[], str] = lambda : pyotp.random_hex()