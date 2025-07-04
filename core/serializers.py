import json
import logging
import re
from datetime import date, timedelta

from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from django.conf import settings

from django.contrib.auth import authenticate, login
from rest_framework.exceptions import (AuthenticationFailed, NotAuthenticated,
                                       NotFound, PermissionDenied)

from .models import SensorData, User, Profession, UserPreference, SensorDataRange
from .services import OTPServiceProvider
from django.db.models import Q, Sum
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class ProfessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profession
        fields = ('id', 'name', 'description', )

class UserPreferenceSerializer(serializers.ModelSerializer):
    language = serializers.CharField(source='locale', read_only=True)
    class Meta:
        model = UserPreference
        fields = ('id', 'language', 'sms_enabled', 'whatsapp_enabled', 'mail_enabled',)
        
    def update(self, instance, validated_data):
        logger.info(f"Updating user preference for user: {instance.user.id}")
        return super().update(instance, validated_data)

class UserLightSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'name', 'name_en', 'phone', 'email', 'personal_id', 'is_staff', )
        

class UserCreateSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(
        required=True,
        help_text=_('Enter phone number'),
        error_messages={
            'required': _('Phone number is required.'),
        }
    )


    EXISTS_MSG = _('User already exists. Please login.')

    EXISTS_BY_PHONE_MSG = _(f'User associated with the provided phone number already exists. Please try to sign in or reach out to us at {settings.HELPLINE_NUMBER}')

    EXISTS_BY_PERSONAL_ID_MSG = _(f"Oops! It looks like there's already an account registered with your national ID. Try to Sign in or contact us at {settings.HELPLINE_NUMBER}")

    class Meta:
        model = User
        fields = ('id', 'phone', 'email', 'personal_id', 'name', 'name_en', 'date_of_birth', 'checked_consent', 'is_otp_verified', 'is_active', 'last_login', 'date_joined', )
        extra_kwargs = {
            'date_of_birth': {
                'required': False
            },
            'email': {
                'required': False,
            },
            'checked_consent': {
                'required': True,
            },
            'personal_id': {
                'required': True,
            }
        }
    def validate(self, data):
        user_is_staff = data.get('is_staff')
        phone = data.get('phone')

        pattern = settings.NON_STAFF_PHONE_REGEX_PATTERN if not user_is_staff else settings.PHONE_REGEX_PATTERN

        if not re.match(pattern, phone):
            raise serializers.ValidationError({
                'phone': [_("Please enter a valid phone number.")]
            })

        if user_is_staff:
            # No further validationn for staff user
            return data

        return data

    def validate_phone(self, phone):
        if User.objects.filter(
            phone=phone,
            is_active=True
        ).exists():
            msg_str = self.EXISTS_BY_PHONE_MSG
            logger.info(msg_str)
            raise serializers.ValidationError(
                msg_str
            )

        return phone

    def validate_email(self, email):
        if User.objects.filter(
        email__iexact=email,
        is_active=True
            ).exists():
            raise serializers.ValidationError(_("User with this email is already registered."))
        return email
    
    
    def create(self, validated_data) -> User:
        request = self.context.get('request')
        personal_id = validated_data['personal_id']
        phone = validated_data['phone']
        phone_validated = False

        # checking if there are inactive users from previous incomplete attempts
        invalid_user = User.objects.filter(
            is_active=False,
            is_otp_verified=False,
        ).filter(
            Q(personal_id=personal_id) |
            Q(phone=phone)
        )

        if invalid_user.exists():
            # deleting so user can be created without raising unique constraints errors
            logger.info(f"Invalid user found with personal_id: {personal_id}, phone: {phone}. Deleting incomplete user data.")

            invalid_user.delete()
            logger.info(f"Deleted invalid user with personal_id: {personal_id}, phone: {phone}.")
        else:
            logger.info(f"No invalid user found with personal_id: {personal_id}, phone: {phone}.")

            
        try:
            success, sid = OTPServiceProvider(to_number=phone).send_otp()
            phone_validated = True

        except Exception as ex:
            msg = _('Did not receive OTP? Please click on the Resend OTP button')
            logger.exception(msg)
            raise serializers.ValidationError({ 'detail': msg })
          
        try:
            # user = User.objects.create_user(**validated_data)
            # Cache the user data instead of saving to the main database
            cache_key = f"user_signup_{phone}" # ! unify the cache key by unifying the phone number later
            cache_data = {
                "validated_data": validated_data,
                "otp_sent": phone_validated,
            }
            cache.set(cache_key, cache_data, timeout=settings.SIGNUP_CACHE_TTL)  # Cache for a few minutes
            logger.info(f"Cached user data for phone: {phone}")
        
        except Exception as ex:
            msg = ex.__str__()
            logger.exception(msg)

            raise serializers.ValidationError({
                'phone': [ msg ]
            })
        
        
        # if phone_validated:
        #     user.mark_phone_verified()
        
        # send_notification_on_user_signup

        return {}


class JwtTokenObtainPairSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password'].required = False
        self.fields['phone'].required = True

    @classmethod
    def get_token(cls, user, full_token: bool = False):
        token = super().get_token(user)
        token['user'] = UserLightSerializer(user, many=False).data

        return token

    def authenticate_client_user(self, request, attrs) -> User:
        # Client User - Passwordless (Only Phone and OTP)
        logger.debug(attrs)

        attrs.update({
            'password': '',
            'email': ''
        })

        if 'otp' not in request.data:
            raise serializers.ValidationError({
                'otp': [_("This field is required")]
            })

        otp = request.data['otp']
        phone = attrs['phone']
            
        try:
            user = OTPServiceProvider(phone).verify_otp(otp)
            logger.info(f"User found for phone: {phone} - {user}")
        except Exception as ex:
            msg = ex.__str__()
            logger.info(msg)
            raise NotAuthenticated(msg)

        try:
            login(request, user, backend='core.services.AuthenticatePhoneWithoutPassword')
        except Exception as ex:
            msg = _('Not Authenticated : Please try again')
            logger.exception(f"{msg} - phone = {phone}")
            raise AuthenticationFailed(msg)

        return user

    def authenticate_staff_user(self, request, attrs) -> User:
        # Staff User - phone with pass
        if 'password' not in attrs:
            raise serializers.ValidationError({
                'password': [_("This field is required")]
            })

        authenticate_kwargs = {
            self.username_field: attrs[self.username_field],
            'password': attrs['password'],
        }
        try:
            authenticate_kwargs['request'] = request
        except KeyError:
            pass

        user = authenticate(**authenticate_kwargs)
        if not user:
            raise NotAuthenticated("Staff User Not Authenticated for given credentials!")
        
        #! activate this later when General user will be able to login without password
        #! Currently, just using this function to authenticate client users along with staff users
        # if not user.is_staff:
        #     raise PermissionDenied(_("Only Allowed for Staffs"))
        # if not user.is_active:
        #     raise AuthenticationFailed(_("Staff account is deactivated. Contact Admin."))
        return user

    def validate(self, attrs):
        request = self.context['request']
        # requested_by_staff = 'is_staff' in request.data and bool(request.data['is_staff']) == True
        requested_by_staff = True
        full_token = request.data.get('full_token')

        if requested_by_staff:
            # Staff User
            self.user = self.authenticate_staff_user(request, attrs)
        else:
            # Client User
            self.user = self.authenticate_client_user(request, attrs)

        refresh = self.get_token(self.user, full_token=full_token)
        data = {}
        data["refresh"] = str(refresh)
        data["access"] = str(refresh.access_token)

        self.user.last_login = now()
        self.user.save(update_fields=['last_login', ])

        data["user"] = UserDetailSerializer(self.user, many=False).data
        data["factory"] = self.user.factories.all().first().factory_name if self.user.factories.exists() else None
        if not data["factory"]:
            raise NotFound(_("No factory found for the user. Contact Admin."))
        return data


class UserPhoneSerializer(serializers.Serializer):
    phone = serializers.RegexField(
        settings.PHONE_REGEX_PATTERN, 
        required=True,
        help_text=_("Enter the phone number"),
        error_messages = {
            'invalid': _("Please enter a valid phone number"),
            "required": _("The phone number is required")
        }
    )
    
    def create(self, validated_data):
        phone = validated_data.get('phone')
        user = User.objects.get(phone=phone)
        
        if not user.is_active:
            raise serializers.ValidationError({
                'detail': _(f"You are not an active user. Contact {settings.HELPLINE_NUMBER}",)
            })
        
        success, sid = OTPServiceProvider(to_number=phone).send_otp()
        return success, sid
    
class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('name', 'name_en', 'first_name', 'last_name', 'email', 'gender', 'profession', 'avatar', 'checked_consent', 'user_type', 'profession', )
        
        def update(self, instance, validated_data):
            new_email = validated_data.get('email')

            if new_email and new_email.strip():
                if new_email != instance.email and instance.is_mail_verified:
                    validated_data['is_mail_verified'] = False

            instance = super().update(instance, validated_data)

            return instance


    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['profession'] = ProfessionSerializer(instance.profession).data
        
        return data

class UserDetailSerializer(serializers.ModelSerializer):
    profession = ProfessionSerializer(many=False, read_only=True)
    preference = UserPreferenceSerializer(many=False, read_only=True)
    class Meta:
        model = User
        exclude = ('username', 'password', 'is_superuser', 'is_staff', 'is_active', 'last_login', )
        
        
class SensorDataSerializer(serializers.ModelSerializer):
    class Meta:
        model = SensorData
        fields = '__all__'  # Include all fields from the model

    def validate(self, data):
        """Log warnings for values exceeding limits without blocking the request."""
        # warnings = []
        
        # if data.get("ph", 0) < 6 or data.get("ph", 0) > 9:
        #     warnings.append("Warning: pH value is out of range (6-9).")
        # if data.get("do", 0) < 4.5 or data.get("do", 0) > 8:
        #     warnings.append("Warning: Dissolved Oxygen is out of range (4.5-8 mg/L).")
        # if data.get("tds", 0) > 2100:
        #     warnings.append("Warning: TDS exceeds 2100 mg/L.")
        # if data.get("tss", 0) > 100:
        #     warnings.append("Warning: TSS exceeds 100 mg/L.")
        # if data.get("bod", 0) > 30:
        #     warnings.append("Warning: BOD exceeds 30 mg/L.")
        # if data.get("cod", 0) > 200:
        #     warnings.append("Warning: COD exceeds 200 mg/L.")
        # if data.get("color", 0) > 150:
        #     warnings.append("Warning: Color exceeds 150 pt.co.")
        # if data.get("temperature", 0) < 25 or data.get("temperature", 0) > 45:
        #     warnings.append("Warning: Temperature is out of range (45-30°C).")

        # if warnings:
        #     logger.warning(f"Sensor Data Warning: {warnings} -- Factory ID = {data.get("factory_id", None)}")
        
        return data  # No blocking, just logs warnings if needed
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        #? Put your equation here.
        #? To access any data, just write :  data.get('field_name')

        # lambda x: (x * 0.12901451) + 6.557098) 0.0074*F28*F28-0.5059*F28+12.695
        data['ph'] = round(data.get('ph') * 0.12901451 + 6.557098,2) if data.get('ph') else data.get('ph') # Example equation, adjust as needed
        # data['do'] = data.get('do') + 5 if data.get('do') else data.get('do')
        # data['temperature'] = data.get('temperature') + 2.5 if data.get('temperature') else data.get('temperature')
        data['bod'] = round(data.get('bod') * 0.03883435 + 6.965596288,2) if data.get('bod') else data.get('bod')
        data['cod'] = round(data.get('cod') * data.get('cod') * 0.0091 -1.3274 * data.get('cod') + 53.578,2) if data.get('cod') else data.get('cod')
        data['tds'] = round(data.get('tds') * 1.31114781 -740.386948,2) if data.get('tds') else data.get('tds')
        data['tss'] = round(data.get('tss') * data.get('tss') * 0.0074 - 0.5059 * data.get('tss') + 12.695,2) if data.get('tss') else data.get('tss')
        # data['color'] = data.get('color') + 5 if data.get('color') else data.get('color')
        
        return data

class SensorDataRangeSerializer(serializers.ModelSerializer):
    class Meta:
        model = SensorDataRange
        fields = (
            'ph_min', 'ph_max',
            'do_min', 'do_max',
            'tds_min', 'tds_max',
            'tss_min', 'tss_max',
            'bod_min', 'bod_max',
            'cod_min', 'cod_max',
            'color_min', 'color_max',
            'temperature_min', 'temperature_max',
        )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        return {
            'temperature': {
                'min': data['temperature_min'],
                'max': data['temperature_max']
            },
            'bod': {
                'min': data['bod_min'],
                'max': data['bod_max']
            },
            'cod': {
                'min': data['cod_min'],
                'max': data['cod_max']
            },
            'ph': {
                'min': data['ph_min'],
                'max': data['ph_max']
            },
            'tds': {
                'min': data['tds_min'],
                'max': data['tds_max']
            },
            'do': {
                'min': data['do_min'],
                'max': data['do_max']
            },
            'color': {
                'min': data['color_min'],
                'max': data['color_max']
            },
            'tss': {
                'min': data['tss_min'],
                'max': data['tss_max']
            },
        }
