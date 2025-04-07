import json
import logging
import os
import random
import time
from abc import ABC, abstractmethod
from django.contrib.auth.backends import BaseBackend
from django.db import IntegrityError
from .models import User, UserPreference
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from contextlib import contextmanager
from django.utils.translation import override as override_trans
from django.conf import settings
from typing import Any, Dict, List, Optional, Tuple
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client as TwilioClient
from .utils import generate_totp
from .models import OTPRecord
from datetime import date, datetime, timedelta, timezone
from enum import Enum
from django.core.cache import cache
from rest_framework.exceptions import (AuthenticationFailed, NotAuthenticated,
                                       NotFound, PermissionDenied,
                                       ValidationError)


logger = logging.getLogger(__name__)


class AuthenticatePhoneWithoutPassword(BaseBackend):
    """
    Override authenticate func
    Passwordless Auth Backend for JWT Phone auth fallback
    """

    def authenticate(self, request, phone=None):
        if phone is None:
            phone = request.data.get('phone', '')

        return User.objects.filter(
            is_staff=False,
            phone=phone,
            is_active=True,
            is_otp_verified=True
        )

class BaseSMSProvider(ABC):
    @abstractmethod
    def send_sms(self, number: str, msg: str) -> Tuple[bool, str]:
        # should return sid/trns_id in implementation
        pass


class TestSMSProvider(BaseSMSProvider):
    def send_sms(self, number, msg) -> Tuple[bool, str]:
        logger.info(f"Message Received To Test User --> {number}")
        logger.info(f"Body --> {msg}")
        sid = 'TEST_MODE_SID'
        return True, sid


class TwilioSMSProvider(BaseSMSProvider):
    client = None

    def __init__(self, sid: str, token: str):
        # init client
        self.client = TwilioClient(sid, token)

    def send_sms(self, number, msg: str) -> Tuple[bool, str]:
        try:
            message = self.client.messages.create(
                body=msg,
                from_=settings.TWILIO_NUMBER,
                to=str(number)
            )
            return True, message.sid

        except TwilioRestException as ex:
            logger.exception(ex.__str__())
            return False, ex.__str__()

class MessagingServiceProvider:
    # Any new provider class has to be added to this resolver dict to be mapped
    test_mode: bool = settings.DEBUG
    chosen_provider = settings.CHOSEN_SMS_PROVIDER

    @classmethod
    def get_provider(cls):
        if cls.test_mode:
            return TestSMSProvider()

        service_providers = {
            "twilio": TwilioSMSProvider(settings.TWILIO_SID, settings.TWILIO_TOKEN),
        }

        service_class = service_providers.get(cls.chosen_provider)
        if service_class is None:
            raise NotImplementedError("SMS service not supported")

        return service_class

class LocaleProvider:
    """
    Provide user locale switching functionalities
    """

    @classmethod
    def get_user_locale(cls, user: User) -> str:
        try:
            return user.preference.locale

        except:
            return get_language()

    @classmethod
    @contextmanager
    def activate_locale_for_user(cls, user: User):
        user_lang = cls.get_user_locale(user)

        with override_trans(user_lang):
            # yield control to the execution block
            yield

    @classmethod
    def get_user_locale_by_phone(cls, number: str) -> str:
        try:
            pref = UserPreference.objects.get(user__phone=number)
            return pref.locale

        except:
            return get_language()

    @classmethod
    @contextmanager
    def activate_locale_for_user_by_number(cls, number: str):
        user_lang = cls.get_user_locale_by_phone(number)

        with override_trans(user_lang):
            # yield control to the execution block
            yield


class BaseMessageProvider(ABC):
    number: str = None
    sms_provider = None
    locale_provider = LocaleProvider

    def __init__(self, to_number: str, *args, **kwargs):
        self.number = to_number

        try:
            self.sms_provider = MessagingServiceProvider.get_provider()
        except Exception as ex:
            raise NotImplemented("Messaging service not found!")

    def should_send_message(self) -> bool:
        return User.objects.filter(
            phone=self.number,
            preference__sms_enabled=True
        ).exists()

    # sends message and returns message id
    def send_message(self, msg: str, use_mail: bool) -> Tuple[bool, str]:
        if not use_mail:
            if not self.should_send_message():
                return False, f"User {self.number} opted out of SMS"

            # with self.locale_provider.activate_locale_for_user_by_number(self.number):
            success, res = self.sms_provider.send_sms(number=self.number, msg=msg)

            return success, res
        else:
            # Send the email with the OTP
            user = User.objects.filter(phone=self.number).first()
            can_send_email = user.email and user.is_mail_verified
            if not can_send_email:
                return False, _("Email is not verified").format(self.number)
            # success, reason = MailingService.send_mail_with_otp(user=user, msg=msg)
            return True, {}


class OTPServiceProvider(BaseMessageProvider):
    test_mode: bool = settings.DEBUG

    def _get_new_otp(self) -> str:
        return generate_totp() if not self.test_mode else settings.TEST_CLIENT_OTP

    def _sanitize_old_unused_otps(self, new_otp_time: datetime):
        old_unused_entries = OTPRecord.objects.filter(
            number=self.number,
            used=False,
            created_at__lt=new_otp_time
        )

        if old_unused_entries.exists():
            old_unused_entries.delete()

    def _create_otp_entry(self, token) -> OTPRecord:
        entry = OTPRecord.objects.create(
            number=self.number,
            token=token,
        )
        logger.info(f"\n\nGENERATED OTP Entry\n\n")
        logger.debug(repr(entry.__dict__))
        return entry

    def send_otp(self, use_mail: bool = False):
        token = self._get_new_otp()
        logger.debug(f"\n\nGENERATED OTP : {token}\n\n")
        new_otp = self._create_otp_entry(token)

        msg = _(f"Your code (OTP) is: {token}. Do not share this code with others.")
        success, sid = self.send_message(msg=msg, use_mail=use_mail)
        if not success and self.should_send_message():
            raise Exception(
                _("Didn’t get the OTP? Please click the 'Resend OTP' button to receive a new OTP"))

        new_otp.update_sid(sid)

        self._sanitize_old_unused_otps(new_otp_time=new_otp.created_at)
        
        # keep it temporarily
        return success, sid

    def verify_otp(self, token: str):
        otp_entry = OTPRecord.objects.filter(
            number=self.number, token=token).order_by('-created_at').first()
        if not otp_entry:
            raise Exception(
                _("Incorrect OTP entered. Please try again."))

        if otp_entry.used:
            raise Exception(_("Incorrect OTP entered. Please try again."))

        if not otp_entry.validate_timeout():
            raise Exception(
                _("OTP has expired. Please click the 'Resend' button to receive a new OTP."))

        # make user verified if already not
        user = User.objects.filter(phone=self.number).first()
        if not user:
            user_data = cache.get(f"user_signup_{self.number}").get("validated_data")
            if not user_data:
                raise Exception(_("User Not Found for {phone}").format(phone=self.number))
            
            try:
                user = User.objects.create_user(**user_data)
            except IntegrityError as ex:
                # unique phone number key throwing error in case of duplicated phone
                logger.info(f"Error while creating user : {ex.__str__()}")
                raise PermissionDenied(self.EXISTS_BY_PHONE_MSG)
            
            except Exception as ex:
                msg = ex.__str__()
                logger.exception(msg)

                raise ValidationError({
                    'phone': [ msg ]
                })
            
            logger.info(
                f"From Cache : user created with phone number {self.number}")

        user.mark_otp_verified()
        logger.info(f"User with ID {user.id} is marked OTP Verified")

        otp_entry.mark_used(user)
        logger.info(
            f"OTP Entry with ID {otp_entry.id} --> Token : {otp_entry.token} is marked as used")

        if not user.is_active:
            user.mark_active()
            logger.info(f"User with ID {user.id} is marked Active")
        
        return user
