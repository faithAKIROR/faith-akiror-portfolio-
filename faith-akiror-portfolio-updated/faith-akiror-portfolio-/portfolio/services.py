import logging

from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMessage

from .models import ContactMessage, SiteSettings

logger = logging.getLogger(__name__)

CONTACT_RATE_LIMIT = 5
CONTACT_RATE_WINDOW_SECONDS = 600


def get_client_ip(request) -> str:
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '') or 'unknown'


def is_contact_rate_limited(request) -> bool:
    ip = get_client_ip(request)
    cache_key = f'portfolio_contact_rl_{ip}'
    count = cache.get(cache_key, 0)
    return count >= CONTACT_RATE_LIMIT


def record_contact_attempt(request) -> None:
    ip = get_client_ip(request)
    cache_key = f'portfolio_contact_rl_{ip}'
    count = cache.get(cache_key, 0)
    cache.set(cache_key, count + 1, CONTACT_RATE_WINDOW_SECONDS)


def process_contact_submission(cleaned_data: dict, request) -> tuple[ContactMessage, str]:
    """Persist contact message and dispatch email via configured backend."""
    site_settings = SiteSettings.objects.filter(is_active=True).order_by('-updated_at').first()
    recipient = (
        (site_settings.contact_recipient_email if site_settings else '')
        or (site_settings.contact_email if site_settings else '')
        or settings.CONTACT_RECIPIENT_EMAIL
        or settings.DEFAULT_FROM_EMAIL
    )

    ip = get_client_ip(request)
    ip_value = None if ip == 'unknown' else ip
    user_agent = (request.META.get('HTTP_USER_AGENT') or '')[:300]

    record = ContactMessage.objects.create(
        name=cleaned_data['name'],
        email=cleaned_data['email'],
        subject=cleaned_data['subject'],
        message=cleaned_data['message'],
        ip_address=ip_value,
        user_agent=user_agent,
    )

    email_body = (
        f"New portfolio inquiry from {record.name} <{record.email}>\n"
        f"Subject: {record.subject}\n\n"
        f"Message:\n{record.message}\n"
    )

    try:
        msg = EmailMessage(
            subject=f'[Portfolio Contact] {record.subject}',
            body=email_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
            reply_to=[record.email],
        )
        msg.send(fail_silently=False)
        record.email_sent = True
        record.save(update_fields=['email_sent'])
    except Exception as exc:
        logger.warning('Contact email delivery failed: %s', exc)
        record.email_error = str(exc)[:300]
        record.save(update_fields=['email_error'])

    record_contact_attempt(request)

    success_msg = (
        site_settings.contact_success_message
        if site_settings and site_settings.contact_success_message
        else 'Thank you for reaching out. Your message has been received.'
    )
    return record, success_msg
