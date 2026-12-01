"""Send transactional email through the Brevo (formerly Sendinblue) HTTP API.

The API key is read from the BREVO_API_KEY environment variable on the server
only. It is never sent to the browser.
"""
import json
import logging
import socket
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)


class BrevoEmailError(Exception):
    """Raised when Brevo does not accept an email. The message is safe to log."""


def send_brevo_email(
    *,
    to_email: str,
    subject: str,
    text_content: str,
    html_content: str | None = None,
    reply_to_email: str | None = None,
    reply_to_name: str | None = None,
) -> str:
    """Send one email via Brevo and return Brevo's messageId.

    Raises BrevoEmailError if the API key is missing, the request fails or
    times out, or Brevo answers with anything other than an accepted message.
    """
    api_key = settings.BREVO_API_KEY
    if not api_key:
        raise BrevoEmailError('BREVO_API_KEY is not configured on the server.')

    payload = {
        'sender': {
            'name': settings.BREVO_SENDER_NAME,
            'email': settings.BREVO_SENDER_EMAIL,
        },
        'to': [{'email': to_email}],
        'subject': subject,
        'textContent': text_content,
    }
    if html_content:
        payload['htmlContent'] = html_content
    if reply_to_email:
        payload['replyTo'] = {'email': reply_to_email, 'name': reply_to_name or reply_to_email}

    request = urllib.request.Request(
        settings.BREVO_API_URL,
        data=json.dumps(payload).encode('utf-8'),
        method='POST',
        headers={
            'accept': 'application/json',
            'content-type': 'application/json',
            'api-key': api_key,
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=settings.BREVO_TIMEOUT_SECONDS) as response:
            status = response.status
            raw_body = response.read().decode('utf-8', errors='replace')
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode('utf-8', errors='replace')[:300]
        raise BrevoEmailError(f'Brevo rejected the email (HTTP {exc.code}): {detail}') from exc
    except (urllib.error.URLError, socket.timeout, TimeoutError) as exc:
        raise BrevoEmailError(f'Could not reach Brevo: {exc}') from exc

    if status not in (200, 201, 202):
        raise BrevoEmailError(f'Unexpected Brevo response status {status}.')

    try:
        message_id = json.loads(raw_body).get('messageId', '')
    except (ValueError, AttributeError) as exc:
        raise BrevoEmailError('Brevo returned an unreadable response.') from exc

    if not message_id:
        raise BrevoEmailError('Brevo did not confirm the message with a messageId.')

    return str(message_id)
