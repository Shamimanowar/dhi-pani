
from django.urls import path
from .views import JwtTokenObtainPairView, UserCreateAPIView, SendUserOTP

urlpatterns = [
    path('auth/jwt/create/', JwtTokenObtainPairView.as_view(), name='custom_token_view'),

    
    # user specific APIs
    # should move to djoser
    path('user/create/', UserCreateAPIView.as_view(), name='user_create_view'),
    path('user/otp/', SendUserOTP.as_view(), name='user_otp_view'),
    
]