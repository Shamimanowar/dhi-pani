
from django.urls import path
from .views import JwtTokenObtainPairView, SettingsAPIView, UserCreateAPIView, SendUserOTP, UserRetrieveUpdateAPIView, UserPreferenceRetrieUpdateAPIView

urlpatterns = [
    path('auth/jwt/create/', JwtTokenObtainPairView.as_view(), name='custom_token_view'),

    
    # user specific APIs
    # should move to djoser
    path('user/create/', UserCreateAPIView.as_view(), name='user_create_view'),
    path('user/otp/', SendUserOTP.as_view(), name='user_otp_view'),
    
    path('user/<uuid:pk>/preference/', UserPreferenceRetrieUpdateAPIView.as_view(), name='user_preference_retrieve_update_view'),
    path('user/<uuid:pk>/', UserRetrieveUpdateAPIView.as_view(), name='user_retrieve_update_view'),
    
    # Settings
    path('settings/', SettingsAPIView.as_view(), name='settings_view'),
]