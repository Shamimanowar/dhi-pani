from django.db import models
import random
import re
from datetime import date, datetime, timedelta, timezone
from enum import Enum
from typing import List, Optional, Tuple
from uuid import uuid4
from django.contrib.auth.models import AbstractUser, Permission
from django.utils.translation import gettext_lazy as _
from .utils import user_logo_upload_path, generate_unique_phone_number
from .managers import UserManager
from extensions import BaseModel
from django.conf import settings

from faker import Factory as FakerFactory



faker_en = FakerFactory.create('en')


class Proffession(BaseModel):
    name = models.CharField(_("Your proffession"), max_length=100, help_text=_("Name of the profession"))

    description = models.TextField(_("Tell us something about your proffession"), blank=True, null=True, help_text=_("Description of the profession"))

    def __str__(self):
        return self.name


class User(AbstractUser):
    
    SERVICE_HOLDER = 'SH'
    SERVICE_PROVIDER = 'SP'
    USER_TYPE_CHOICES = [
        (SERVICE_HOLDER, 'Service Holder'),
        (SERVICE_PROVIDER, 'Service Provider'),
    ]
    
    # Gender choices
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    GENDER_CHOICES = [
        (MALE, "Male"),
        (FEMALE, "Female"),
        (OTHER, "Other"),
    ]
    
    
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)

    email = models.EmailField(max_length=254,  default=None, null=True, blank=True, help_text=_("Mail address"))

    name = models.CharField(max_length=100, blank=True, null=True, help_text=_("Full name of user (In his/her language)"))

    name_en = models.CharField(max_length=100, blank=True, null=True, help_text=_("Name of user (In English)"))

    phone = models.CharField(max_length=17, blank=False, null=False, unique=True, help_text=_("Country code is required. Ex:+234*********"))
    
    avatar = models.ImageField(upload_to=user_logo_upload_path, null=True, blank=True)

    address = models.CharField(max_length=255, help_text=_("Your local address"))

    is_otp_verified = models.BooleanField(_("OTP Verified"), default=False, db_index=True)

    is_mail_verified = models.BooleanField(_("Mail verified"), default=False, db_index=True)

    is_phone_verified = models.BooleanField(_("Phone ownership verified"), default=False, db_index=True)

    personal_id = models.CharField(max_length=10, blank=True, null=True, db_index=True, help_text=_("Your National ID number"))

    date_of_birth = models.DateField(_("Date of Birth"), auto_now=False, auto_now_add=False, blank=True, null=True, default=None, help_text=_("Date of Birth"))
    
    gender = models.CharField(_("Gender"), max_length=10, choices=GENDER_CHOICES, blank=True, null=True, help_text=_("Your gender"), default=None)

    proffession = models.ForeignKey(Proffession, verbose_name=_("Proffession"), on_delete=models.SET_NULL, null=True, blank=True, related_name='users', help_text=_("Your proffession"))
    
    checked_consent = models.BooleanField(_("Checked Consent"), default=False, help_text=_("Agreed to terms of use consent on sign up"))

    user_type = models.CharField(max_length=4, choices=USER_TYPE_CHOICES, default=SERVICE_HOLDER, help_text=_("Specify if the user is a service holder or service provider"))

    updated_at = models.DateTimeField(auto_now=True)


    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []
    # service_holder = ServiceHolderManager()
    # service_provider = ServiceProviderManager()
    objects = UserManager()
    
    def __str__(self):
        return self.name_en if self.name_en else self.phone
    
    @property
    def should_verify_mail(self) -> bool:
        return not self.is_mail_verified and self.email is not None

    def mark_active(self):
        self.is_active = True
        self.save(update_fields=['is_active', ])
    
    def mark_otp_verified(self):
        self.is_otp_verified = True
        self.save(update_fields=['is_otp_verified', ])
        
    def mark_mail_verified(self):
        self.is_mail_verified = True
        self.save(update_fields=['is_mail_verified', ])

    def mark_phone_verified(self):
        self.is_phone_verified = True
        self.save(update_fields=['is_phone_verified', ])
        
    def mock_user_data(self):
        self.name = faker_en.name()
        self.name_en = faker_en.name()
        self.email = faker_en.email()
        self.phone = generate_unique_phone_number()
        self.address = faker_en.address()
        self.save(update_fields=['name', 'name_en', ])


class UserPreference(BaseModel):
    user = models.OneToOneField(User, verbose_name=_("User"), on_delete=models.CASCADE, related_name='preference')

    sms_enabled = models.BooleanField(_("Receive SMS"), default=True)

    whatsapp_enabled = models.BooleanField(_("Receive WhatsApp Messages"), default=True)

    mail_enabled = models.BooleanField(_("Receive Mails"), default=True)

    locale = models.CharField(_("Preferred Locale"), max_length=2, choices=settings.LANGUAGES, blank=True, default='en')

    class Meta:
        verbose_name = _("Preference")
        verbose_name_plural = _("Preferences")
        

class OTPRecord(BaseModel):
    number = models.CharField(max_length=20, blank=False, null=False, help_text=_("Number that needs to be validated"), db_index=True)

    token = models.CharField(max_length=8, null=True, blank=True, help_text=_("Token that is sent by number"), db_index=True)

    count = models.IntegerField(default=1)

    message_id = models.CharField(max_length=100, blank=True, null=True, help_text=_("Message SID"))

    used = models.BooleanField(_("Used in Login?"), default=False, editable=False, help_text=_("If already used in login"))

    used_by = models.ForeignKey(User, verbose_name=_("OTP Used By"), null=True, blank=True, on_delete=models.SET_NULL, related_name='used_otps', help_text=_("OTP used by user"))

    class Meta:
        verbose_name = _('OTP Record')
        verbose_name_plural = _('OTP Records')

    def __str__(self):
        return f"{self.number} -> {self.token}" if self.token else self.number

    def mark_used(self, user: User = None):
        self.used = True
        self.save(update_fields=['used', ])

        if user:
            self.used_by = user
            self.save(update_fields=['used_by', ])

    def validate_timeout(self) -> bool:
        time_elapsed = datetime.now(tz=timezone.utc) - self.updated_at
        return time_elapsed <= timedelta(seconds=settings.TOTP_TIMEOUT_SECONDS)

    def update_sid(self, sid: str):
        self.message_id = sid
        self.save(update_fields=['message_id', ])