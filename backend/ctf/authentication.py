import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

User = get_user_model()


class CTFTokenAuthentication(BaseAuthentication):
    def authenticate_header(self, request):
        return 'Bearer'

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != b'bearer':
            return None
        if len(parts) != 2:
            raise AuthenticationFailed('Invalid authorization header.')
        try:
            claims = jwt.decode(
                parts[1], settings.CTF_JWT_SECRET, algorithms=['HS256'],
                audience='ctf', issuer='algoquest',
                options={'require': ['exp', 'iss', 'aud', 'sub']},
            )
        except jwt.PyJWTError:
            return None
        user_id = claims.get('sub')
        try:
            user = User.objects.get(pk=user_id)
        except (User.DoesNotExist, ValueError):
            raise AuthenticationFailed('Invalid user.')
        user.is_staff = claims.get('is_staff', False)
        return user, claims
