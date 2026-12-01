from django.contrib.auth.models import User

from .models import normalize_phone


class EmailOrUsernameBackend:
    """Вход по email, имени пользователя или номеру телефона."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        identifier = username.strip()
        user = User.objects.filter(username__iexact=identifier).first()
        if user is None:
            user = User.objects.filter(email__iexact=identifier).first()

        if user is None:
            key = normalize_phone(identifier)
            if key:
                user = (
                    User.objects.filter(profile__phone_key=key)
                    .select_related('profile')
                    .first()
                )

        if user and user.check_password(password):
            return user
        return None

    def get_user(self, user_id):
        return User.objects.filter(pk=user_id).first()
