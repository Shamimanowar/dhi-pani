import os
import random
import logging
from slugify import slugify
from django.conf import settings
import pyotp
from typing import Callable, List, Tuple

def get_instance_folder_path(instance) -> str:
    name = None
    if hasattr(instance, 'user'):
        try:
            name = instance.user.name_en
        except:
            name = "invenshape user"

    elif hasattr(instance, 'name_en'):
        name = instance.name_en

    if name:
        name = slugify(name, separator='_')
    else:
        name = instance.__class__.__name__

    try:
        id_part = str(instance.user.id if hasattr(instance, 'user') else instance.id)[-8:]
    except:
        id_part = str(random.randint(10000000, 30000000))
    return f"{name}_{id_part}"

def user_logo_upload_path(instance, filename) -> str:
    return os.path.join('users', get_instance_folder_path(instance), 'logo', filename)


def generate_unique_phone_number():
    # Generate a random 10-digit phone number
    local_number = ''.join([str(random.randint(0, 9)) for _ in range(10)])
    # Combine with the country code +234
    phone_number = f'+234{local_number}'
    return phone_number

totp = pyotp.TOTP(settings.OTP_SALT, digits=4, interval=settings.TOTP_TIMEOUT_SECONDS)

generate_totp: Callable[[], str] = lambda : totp.now()
