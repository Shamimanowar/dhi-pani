from django.db import models
import random
import re
from datetime import date, datetime, timedelta, timezone
from enum import Enum
from typing import List, Optional, Tuple
from uuid import uuid4
from django.contrib.auth.models import AbstractUser, Permission
from django.utils.translation import gettext_lazy as _
from .utils import generate_unique_phone_number
from .managers import UserManager
from extensions import BaseModel, generate_hex_encoded_secret
from django.conf import settings

# from faker import Factory as FakerFactory



# faker_en = FakerFactory.create('en')


class Profession(BaseModel):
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

    phone = models.CharField(max_length=17, blank=False, null=False, unique=True, help_text=_("Country code is required. Ex:+880 *********"))

    address = models.CharField(max_length=255, help_text=_("Your local address"))

    is_otp_verified = models.BooleanField(_("OTP Verified"), default=False, db_index=True)

    is_mail_verified = models.BooleanField(_("Mail verified"), default=False, db_index=True)

    is_phone_verified = models.BooleanField(_("Phone ownership verified"), default=False, db_index=True)

    personal_id = models.CharField(max_length=10, blank=True, null=True, db_index=True, help_text=_("Your National ID number"))

    date_of_birth = models.DateField(_("Date of Birth"), auto_now=False, auto_now_add=False, blank=True, null=True, default=None, help_text=_("Date of Birth"))
    
    gender = models.CharField(_("Gender"), max_length=10, choices=GENDER_CHOICES, blank=True, null=True, help_text=_("Your gender"), default=None)

    profession = models.ForeignKey(Profession, verbose_name=_("Profession"), on_delete=models.SET_NULL, null=True, blank=True, related_name='users', help_text=_("Your profession"))

    user_type = models.CharField(max_length=4, choices=USER_TYPE_CHOICES, default=SERVICE_HOLDER, help_text=_("Specify if the user is a service holder or service provider"))

    updated_at = models.DateTimeField(auto_now=True)


    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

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
        
    # def mock_user_data(self):
    #     self.name = faker_en.name()
    #     self.email = faker_en.email()
    #     self.phone = generate_unique_phone_number()
    #     self.address = faker_en.address()
    #     self.save(update_fields=['name', ])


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
        

class Factory(BaseModel):
    factory_id = models.CharField(max_length=50, unique=True, help_text="Unique identifier for the factory")
    factory_name = models.CharField(max_length=255, null=True, blank=True, help_text="Name of the factory")
    city = models.CharField(max_length=100, null=True, blank=True, help_text="City where the factory is located")
    zip_code = models.CharField(max_length=10, null=True, blank=True, help_text="ZIP code for the factory location")
    managed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, help_text="User managing the factory", related_name="factories")
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True, help_text="Record creation timestamp")

    class Meta:
        verbose_name_plural = "Factories"
    
    def __str__(self):
        return f"{self.factory_name} ({self.city}) - Managed by {self.managed_by}"


class SensorData(models.Model):
    factory = models.ForeignKey(Factory, on_delete=models.CASCADE)
    topic_id = models.IntegerField(db_index=True, help_text="Topic identifier for categorization")  # Add topic_id field
    ph = models.FloatField( null=True, blank=True, help_text="pH value (Min: 6, Max: 9)")
    do = models.FloatField( null=True, blank=True, help_text="Dissolved Oxygen in mg/L (Min: 4.5, Max: 8)")
    tds = models.FloatField(null=True, blank=True, help_text="Total Dissolved Solids in mg/L (Max: 2100)")
    tss = models.FloatField(null=True, blank=True, help_text="Total Suspended Solids in mg/L (Max: 100)")
    bod = models.FloatField(null=True, blank=True, help_text="Biochemical Oxygen Demand in mg/L (Max: 30)")
    cod = models.FloatField(null=True, blank=True, help_text="Chemical Oxygen Demand in mg/L (Max: 200)")
    color = models.FloatField(null=True, blank=True, help_text="Color in pt.co units (Max: 150)")
    temperature = models.FloatField(null=True, blank=True, help_text="Temperature in °C (Min: 25, Max: 30)")
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True, help_text="Timestamp of the recorded data")
    sensor_data_timestamp = models.DateTimeField(auto_now_add=False, blank=True, null=True, help_text="Timestamp when the sensor data was collected")
    
    class Meta:
        verbose_name_plural = "Sensor Data"
    
    def __str__(self):
        return f"Sensor Data (Topic: {self.topic_id}) - {self.timestamp}"


class SensorDataRange(models.Model):
    ph_min = models.FloatField(default=6.0, help_text="Minimum pH value")
    ph_max = models.FloatField(default=9.0, help_text="Maximum pH value")

    do_min = models.FloatField(default=4.5, help_text="Minimum Dissolved Oxygen (mg/L)")
    do_max = models.FloatField(default=8.0, help_text="Maximum Dissolved Oxygen (mg/L)")

    tds_min = models.PositiveIntegerField(default=500, help_text="Minimum Total Dissolved Solids (mg/L)")
    tds_max = models.PositiveIntegerField(default=2100, help_text="Maximum Total Dissolved Solids (mg/L)")

    tss_min = models.PositiveIntegerField(default=10, help_text="Minimum Total Suspended Solids (mg/L)")
    tss_max = models.PositiveIntegerField(default=100, help_text="Maximum Total Suspended Solids (mg/L)")

    bod_min = models.PositiveIntegerField(default=5, help_text="Minimum Biochemical Oxygen Demand (mg/L)")
    bod_max = models.PositiveIntegerField(default=30, help_text="Maximum Biochemical Oxygen Demand (mg/L)")

    cod_min = models.PositiveIntegerField(default=50, help_text="Minimum Chemical Oxygen Demand (mg/L)")
    cod_max = models.PositiveIntegerField(default=200, help_text="Maximum Chemical Oxygen Demand (mg/L)")

    color_min = models.PositiveIntegerField(default=50, help_text="Minimum Color (pt.co units)")
    color_max = models.PositiveIntegerField(default=150, help_text="Maximum Color (pt.co units)")

    temperature_min = models.FloatField(default=25.0, help_text="Minimum Temperature (°C)")
    temperature_max = models.FloatField(default=30.0, help_text="Maximum Temperature (°C)")

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Sensor Data Range Configuration"


class ApplicationToken(BaseModel):
    app_name = models.CharField(_("Application Name"), max_length=150, null=False, blank=False, unique=True)

    token  = models.CharField(_("Token"), max_length=40, null=True, blank=False, help_text=_("App tokens are auto generated"))

    description = models.TextField(_("Description"), blank=True, null=True)

    activated = models.BooleanField(_("Activated"), default=True)

    expired_at = models.DateTimeField(_("Expiry Date"), auto_now=False, auto_now_add=False, null=True, blank=True, default=None)

    user = models.ForeignKey(User, verbose_name=_("User"), on_delete=models.SET_NULL, blank=True, null=True, related_name='app_tokens')

    factories = models.ManyToManyField(Factory, verbose_name=_("Associated Factories"), blank=True, related_name='app_tokens', help_text=_("Factories that this token can access"))
    
    class Meta:
        verbose_name = _('Application Token')
        verbose_name_plural = _('Application Tokens')

    def __str__(self):
        return self.app_name

    def is_valid(self) -> bool:
        if not self.activated:
            return False

        if not self.expired_at:
            return True

        return datetime.now(tz=timezone.utc) < self.expired_at

    def save(self, *args, **kwargs):
        if not self.token:
            self.token = generate_hex_encoded_secret()

        return super().save(*args, **kwargs)

    def regenerate_token(self):
        self.token = generate_hex_encoded_secret()
        self.save(update_fields=['token', ])