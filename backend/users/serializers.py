# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()

from django.core.exceptions import ValidationError as DjangoValidationError

from .validators import BreachedPasswordValidator


class UserSerializer(serializers.ModelSerializer):
    """User serializer with camelCase output."""

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'phone', 'avatar']

    def to_representation(self, instance):
        return {
            'id': str(instance.id),
            'email': instance.email,
            'name': instance.first_name or instance.username,
            'phone': instance.phone or '',
            'avatar': instance.avatar or '',
        }


class SignupSerializer(serializers.Serializer):
    """Serializer for user signup."""
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=15, required=False, allow_blank=True)
    password = serializers.CharField(min_length=6, write_only=True)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_password(self, value):
        try:
            BreachedPasswordValidator().validate(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['email'],
            email=validated_data['email'],
            first_name=validated_data['name'],
            phone=validated_data.get('phone', ''),
            password=validated_data['password']
        )
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login."""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class RequestOTPSerializer(serializers.Serializer):
    """Serializer for requesting a login OTP. No account creation happens here."""
    email = serializers.EmailField()


class VerifyOTPSerializer(serializers.Serializer):
    """Serializer for verifying a login OTP."""
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=12, write_only=True)
