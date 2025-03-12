from django.conf import settings
from django.contrib.auth.models import BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.db import models

class UserManager(BaseUserManager):
    """Define a model manager for User model with no username field."""
    use_in_migrations = True

    def _create_user(self, email, password=None, **extra_fields):
        """Create and save a User with,
         Phone, email (optional) and password (optional)."""

        phone_number = extra_fields['phone']

        user = self.model(email=email, username=phone_number, **extra_fields)

        if password:
            user.set_password(password)

        # mark active from the get go for staffs and superadmin, so won't need to activate via mail
        user.is_active = extra_fields['is_superuser'] or extra_fields['is_staff']

        user.save(using=self._db)
        return user

    def create_user(self, email=None, password=None, **extra_fields):
        """Create and save a regular User with the given email and password."""
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_staff_user(self, email=None, password=None, **extra_fields):
        """Create and save a staff/ops User with the given email and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email=None, password=None, **extra_fields):
        """Create and save a SuperUser with the given email and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self._create_user(email, password, **extra_fields)

#     def get_by_natural_key(self, name):
#         return self.get(name=name)


# class ServiceHolderManager(UserManager):
#     def get_queryset(self):
#         return super().get_queryset().filter(user_type='SH')

#     def get_by_natural_key(self, name):
#         return self.get(name=name)

# class ServiceProviderManager(UserManager):
#     def get_queryset(self):
#         return super().get_queryset().filter(user_type='SP')

#     def get_by_natural_key(self, name):
#         return self.get(name=name)