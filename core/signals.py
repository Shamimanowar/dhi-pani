import logging
from .models import User, UserPreference
from django.dispatch import receiver
from django.db.models.signals import post_save
from django.utils.translation import gettext_lazy as _


logger = logging.getLogger(__name__)

@receiver(post_save, sender=User)
def create_user_related_entries(sender, instance, created, *args, **kwargs):
    if created:
        """
        Create related info objects on user creation
        """
        try:
            UserPreference.objects.create(user=instance)
            logger.info(f'user post_save hook created related pref object for User {instance}')

        except Exception as ex:
            logger.exception('create_user_pref post_save hook failed')