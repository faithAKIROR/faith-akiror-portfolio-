import html
import logging

from django.conf import settings
from django.core.cache import cache

from .brevo import BrevoEmailError, send_brevo_email
from .models import ContactMessage, SiteSettings

logger = logging.getLogger(__name__)

CONTACT_RATE_LIMIT = 5
CONTACT_RATE_WINDOW_SECONDS = 600

# Contact-form results sent without JavaScript are tagged so the page shows them
# inside the form (below the Send Message button) instead of in the site-wide notice.
CONTACT_TAG = 'contact'

CONTACT_SUCCESS_MESSAGE = (
    'Thank you for reaching out!\n\n'
    'Your message has been sent successfully. I appreciate you taking the time to connect '
    'with me and will get back to you as soon as possible.\n\n'
    'Have a wonderful day!'
)
CONTACT_FAILURE_MESSAGE = (
    'Sorry, your message could not be sent right now. Please try again in a few minutes.'
)
CONTACT_DISABLED_MESSAGE = 'The contact form is currently disabled.'
CONTACT_RATE_LIMIT_MESSAGE = (
    'Too many messages sent recently. Please wait a few minutes before sending another message.'
)


def get_client_ip(request) -> str:
    """Return the client address used for rate limiting.

    Render's proxy appends the real client address to X-Forwarded-For, so the
    right-most entry is the one the visitor cannot forge. The left-most entry
    is whatever the visitor sent, so using it would let anyone bypass the limit.
    """
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        return forwarded.split(',')[-1].strip()
    return request.META.get('REMOTE_ADDR', '') or 'unknown'


def _rate_limit_key(request) -> str:
    return f'portfolio_contact_rl_{get_client_ip(request)}'


def is_contact_rate_limited(request) -> bool:
    return cache.get(_rate_limit_key(request), 0) >= CONTACT_RATE_LIMIT


def record_contact_attempt(request) -> None:
    key = _rate_limit_key(request)
    cache.set(key, cache.get(key, 0) + 1, CONTACT_RATE_WINDOW_SECONDS)


def contact_block(request, site_settings) -> tuple[str, int] | None:
    """Return (message, http_status) when the form must not accept this request, else None.

    Shared by the HTML form view and the JSON API so both enforce the same rules.
    """
    if site_settings and not site_settings.contact_form_enabled:
        return CONTACT_DISABLED_MESSAGE, 403
    if is_contact_rate_limited(request):
        return CONTACT_RATE_LIMIT_MESSAGE, 429
    return None


def _notification_html(record: ContactMessage) -> str:
    """HTML version of the notification. Every visitor-supplied value is escaped."""
    rows = [
        ('From', f'{html.escape(record.name)} &lt;<a href="mailto:{html.escape(record.email)}">{html.escape(record.email)}</a>&gt;'),
        ('Subject', html.escape(record.subject)),
    ]
    row_html = ''.join(
        f'<tr><td style="padding:6px 12px 6px 0;color:#5b6b70;vertical-align:top;">{label}</td>'
        f'<td style="padding:6px 0;color:#081F26;">{value}</td></tr>'
        for label, value in rows
    )
    message_html = html.escape(record.message).replace('\n', '<br>')
    return (
        '<div style="font-family:Arial,Helvetica,sans-serif;background:#f4f7f7;padding:24px;">'
        '<div style="max-width:600px;margin:0 auto;background:#ffffff;border-radius:12px;padding:28px;">'
        '<p style="margin:0 0 4px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#236871;">'
        'New portfolio inquiry</p>'
        '<h2 style="margin:0 0 16px;font-size:20px;color:#081F26;">'
        f'{html.escape(record.subject)}</h2>'
        f'<table role="presentation" style="border-collapse:collapse;font-size:14px;">{row_html}</table>'
        '<div style="margin:20px 0;padding:16px;background:#f4f7f7;border-left:4px solid #7EFC9F;'
        f'border-radius:6px;font-size:15px;line-height:1.6;color:#081F26;">{message_html}</div>'
        '<p style="margin:0;font-size:13px;color:#5b6b70;">'
        f'Reply to this email to answer {html.escape(record.name)} directly.</p>'
        '</div></div>'
    )


def _notification_text(record: ContactMessage) -> str:
    return (
        f"New portfolio inquiry from {record.name} <{record.email}>\n"
        f"Subject: {record.subject}\n\n"
        f"Message:\n{record.message}\n"
    )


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

    sent = False
    try:
        send_brevo_email(
            to_email=recipient,
            subject=f'[Portfolio Contact] {record.subject}',
            text_content=_notification_text(record),
            html_content=_notification_html(record),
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
