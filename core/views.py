
import os
from typing import List, Optional, Tuple
import logging
from .serializers import JwtTokenObtainPairSerializer, UserCreateSerializer, UserPhoneSerializer
from django.contrib.auth.models import Permission
from django.shortcuts import get_object_or_404

from django.utils.translation import gettext_lazy as _

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status, generics

from .models import User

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
        