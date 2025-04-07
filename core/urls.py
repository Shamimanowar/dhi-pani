
from django.urls import path
from .views import JwtTokenObtainPairView, UserCreateAPIView, SendUserOTP, UserRetrieveUpdateAPIView, UserProfessionsAPIView

urlpatterns = [
    path('auth/jwt/create/', JwtTokenObtainPairView.as_view(), name='custom_token_view'),

    
    # user specific APIs
    # should move to djoser
    path('user/create/', UserCreateAPIView.as_view(), name='user_create_view'),
    path('user/otp/', SendUserOTP.as_view(), name='user_otp_view'),
    
    path('user/<uuid:pk>/', UserRetrieveUpdateAPIView.as_view(), name='user_retrieve_update_view'),

    # user professions
    path('professions/', UserProfessionsAPIView.as_view(), name='professions_view'),
]