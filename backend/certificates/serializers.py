from rest_framework import serializers

from .models import CertificateRequest


class CertificateRequestSubmitSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateRequest
        fields = ['project_url', 'demo_url', 'linkedin_url']
        extra_kwargs = {
            'demo_url': {'required': False},
            'linkedin_url': {'required': False},
        }
