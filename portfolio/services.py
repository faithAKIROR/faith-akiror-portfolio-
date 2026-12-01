import logging

from django.conf import settings
from django.core.cache import cache

from .brevo import BrevoEmailError, send_brevo_email
from .models import ContactMessage, SiteSettings

logger = logging.getLogger(__name__)

CONTACT_RATE_LIMIT = 5
CONTACT_RATE_WINDOW_SECONDS = 600

CONTACT_SUCCESS_MESSAGE = (
    'Thank you for reaching out!\n\n'
    'Your message has been sent successfully. I appreciate you taking the time to connect '
    'with me and will get back to you as soon as possible.\n\n'
    'Have a wonderful day!'
)
CONTACT_FAILURE_MESSAGE = (
    'Sorry, your message could not be sent right now. Please try again in a few minutes.'
)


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


def process_contact_submission(cleaned_data: dict, request) -> tuple[ContactMessage, bool, str]:
    """Persist the message, send it through Brevo and report whether Brevo accepted it.

    Returns (record, sent, message). `sent` is True only when Brevo confirmed the
    email; `message` is the text the visitor should see in either case.
    """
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

    sent = False
    try:
        send_brevo_email(
            to_email=recipient,
            subject=f'[Portfolio Contact] {record.subject}',
            text_content=email_body,
            reply_to_email=record.email,
            reply_to_name=record.name,
        )
        sent = True
    except BrevoEmailError as exc:
        logger.error('Contact email was not accepted by Brevo: %s', exc)
        record.email_error = str(exc)[:300]
    except Exception as exc:  # unexpected bug: still report failure to the visitor
        logger.exception('Unexpected error while sending contact email')
        record.email_error = f'Unexpected error: {exc}'[:300]

    record.email_sent = sent
    record.save(update_fields=['email_sent', 'email_error'])

    record_contact_attempt(request)

    if sent:
        return record, True, CONTACT_SUCCESS_MESSAGE
    return record, False, CONTACT_FAILURE_MESSAGE
