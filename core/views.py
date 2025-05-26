import os
from typing import List, Optional, Tuple
import logging

from django.conf import settings

from core.filter import SensorDataFilter
from extensions.abstracts.auth import AuthenticateApplication
from .serializers import JwtTokenObtainPairSerializer, SensorDataSerializer, UserCreateSerializer, UserPhoneSerializer, UserPreferenceSerializer, UserUpdateSerializer, UserDetailSerializer, SensorDataRangeSerializer

from django.utils.translation import gettext_lazy as _

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status, generics

from .models import SensorData, User, SensorDataRange

logger = logging.getLogger(__name__)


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
    

class SensorDataView(generics.ListCreateAPIView):
    queryset = SensorData.objects.order_by('-timestamp')
    serializer_class = SensorDataSerializer
    filterset_class = SensorDataFilter
    
    def get_authentication(self):
        # Use the custom authentication class
        return [AuthenticateApplication()]
    
    def get(self, request, *args, **kwargs):
        queryset = self.queryset.filter(factory__in=request.user.factories.all())
        filtered_queryset = self.filter_queryset(queryset)
        page = self.paginate_queryset(filtered_queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            _sensor_data = serializer.save()
            return Response(
                {"message": "Sensor data recorded successfully!", "data": serializer.data},
                status=status.HTTP_201_CREATED
            )
        
        return Response(f"Unsuccessful request for factory {request.data.get("factory_id", None)}")
    

class SensorDataRangeView(generics.RetrieveAPIView):
    queryset = SensorDataRange.objects.all()
    serializer_class = SensorDataRangeSerializer
    permission_classes = (AllowAny, )

    def get_object(self):
        # Return the latest SensorDataRange instance
        return self.get_queryset().order_by('-updated_at').first()


