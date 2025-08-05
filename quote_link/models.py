import uuid
from django.db import models
from django.utils import timezone


class QuoteLink(models.Model):
    """
    Генератор «уникальных» ссылок для формы котировки.
    """

    token = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        help_text="Уникальный идентификатор ссылки",
    )
    created_at = models.DateTimeField(
        auto_now_add=True, help_text="Когда ссылка была создана"
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Если указано — после этой даты ссылка недействительна",
    )

    def is_expired(self) -> bool:
        """True, если сейчас уже после expires_at."""
        return self.expires_at is not None and timezone.now() > self.expires_at

    def __str__(self):
        return str(self.token)
