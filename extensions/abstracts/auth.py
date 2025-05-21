import logging

from django.utils.translation import gettext_lazy as _

from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from core.models import ApplicationToken

logger = logging.getLogger(__name__)


class AuthenticateApplication(BaseAuthentication):
    """
    Provides user auth functionalities using provisioned app tokens
    """
    pass

    # def authenticate(self, request):
    #     token = request.META.get('HTTP_X_APP_AUTH')

    #     if token is None:
    #         # logger.info("NO TOKEN AT ALL")
    #         return None

    #     entry = ApplicationToken.objects.filter(
    #         token=token
    #     ).first()

    #     if not entry:
    #         return None

    #     if not entry.is_valid():
    #         # logger.info("APP Token is not valid")
    #         raise AuthenticationFailed(_('Application token is not valid'))

    #     logger.info(f"Valid App Token Provided for {entry.user}")
    #     if not entry.user.is_system_user:
    #         raise AuthenticationFailed(_('Not a system user'))

    #     return (entry.user, None)