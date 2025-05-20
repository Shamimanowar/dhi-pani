import os
import random
import logging
from slugify import slugify
from django.conf import settings
import pyotp
from typing import Callable, List, Tuple

def generate_unique_phone_number():
    # Generate a random 10-digit phone number
    local_number = ''.join([str(random.randint(0, 9)) for _ in range(10)])
    # Combine with the country code +234
    phone_number = f'+234{local_number}'
    return phone_number

totp = pyotp.TOTP(settings.OTP_SALT, digits=4, interval=settings.TOTP_TIMEOUT_SECONDS)

generate_totp: Callable[[], str] = lambda : totp.now()
