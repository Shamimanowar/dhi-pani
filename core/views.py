
import os
from typing import List, Optional, Tuple
import logging

from django.conf import settings
from .serializers import JwtTokenObtainPairSerializer, UserCreateSerializer, UserPhoneSerializer, UserPreferenceSerializer, UserUpdateSerializer, UserDetailSerializer, ProfessionSerializer
from django.contrib.auth.models import Permission
from django.shortcuts import get_object_or_404

from django.utils.translation import gettext_lazy as _

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status, generics

from .models import User, Profession, UserPreference
from extensions.utilities import get_obj_list_from_choices

logger = logging.getLogger(__name__)


class SettingsAPIView(APIView):
    permission_classes = (AllowAny, )
    authentication_classes = ()
    
    def get(self, request, *args, **kwargs):
        
        response = {
            "app_version": settings.APP_VERSION,
            "app_name": settings.APP_NAME,
            "app_env": settings.APP_ENV,
            "app_domain": settings.APP_DOMAIN,
            "languages": settings.LANGUAGES,
            
            "professions": ProfessionSerializer(Profession.objects.all(), many=True).data,
            "gender": get_obj_list_from_choices(User.GENDER_CHOICES),
            "user_types": get_obj_list_from_choices(User.USER_TYPE_CHOICES),
            
        }
        return Response(response, status=status.HTTP_200_OK)

class UserCreateAPIView(APIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny, )
    authentication_classes = ()
    serializer_class = UserCreateSerializer
    
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        user_data = serializer.validated_data
        
        serializer.save()
        return Response({
            'detail': _(f"The OTP has been sent to your phone {user_data.get('phone')}"),
        }, status=status.HTTP_201_CREATED)
    
    
# custom jwt generator view
class JwtTokenObtainPairView(TokenObtainPairView):
    permission_classes = (AllowAny, )
    serializer_class = JwtTokenObtainPairSerializer


class SendUserOTP(APIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny, )
    authentication_classes = ()
    serializer_class = UserPhoneSerializer
    
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data.get('phone')
        
        serializer.save()
        
        return Response({
            'detail': _(f"The OTP has been sent to your phone {phone}"),
        }, status=status.HTTP_201_CREATED)


class UserRetrieveUpdateAPIView(generics.RetrieveUpdateAPIView):
    
    queryset = User.objects.all()
    permission_classes = (IsAuthenticated, )
    serializer_class = UserUpdateSerializer
    
    def get_object(self):
        return self.request.user
    
    def get(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = UserDetailSerializer(user)
        return Response(serializer.data)

    def patch(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.serializer_class(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    
class UserPreferenceRetrieUpdateAPIView(generics.RetrieveUpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserPreferenceSerializer
    permission_classes = (IsAuthenticated, )
    
    def patch(self, request, pk, *args, **kwargs):
        user = self.queryset.get(pk=pk)
        serializer = self.serializer_class(user.preference, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        
        return Response(serializer.data)