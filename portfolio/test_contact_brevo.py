import time

import pytest
from django.core.cache import cache
from django.urls import reverse

from portfolio.models import ContactMessage
from portfolio.services import CONTACT_FAILURE_MESSAGE, CONTACT_SUCCESS_MESSAGE

EXACT_THANK_YOU = (
    'Thank you for reaching out!\n\n'
    'Your message has been sent successfully. I appreciate you taking the time to connect '
    'with me and will get back to you as soon as possible.\n\n'
    'Have a wonderful day!'
)

PAYLOAD = {
    'name': 'Alex Recruiter',
    'email': 'alex@example.org',
    'subject': 'Senior Full-Stack Role',
    'message': 'Hello Faith, we would love to discuss an engineering opportunity with you.',
    'website': '',
}


def _post(client, data=None):
    return client.post(
        reverse('portfolio:home'),
        data=data or PAYLOAD,
        HTTP_X_REQUESTED_WITH='XMLHttpRequest',
    )


@pytest.mark.django_db
def test_success_returns_exact_thank_you_and_brevo_gets_api_key_header(client, seeded_db, brevo_stub):
    resp = _post(client)
    assert resp.status_code == 201
    assert resp.json() == {'ok': True, 'message': EXACT_THANK_YOU}
    assert CONTACT_SUCCESS_MESSAGE == EXACT_THANK_YOU

    headers, payload = brevo_stub.requests[0]
    assert headers['api-key'] == 'xkeysib-test-key'
    assert payload['sender'] == {'name': 'Portfolio Test', 'email': 'noreply@faithakilor.dev'}
    assert payload['textContent'].startswith('New portfolio inquiry from Alex Recruiter')
    assert ContactMessage.objects.get().email_sent is True


@pytest.mark.django_db
def test_brevo_rejection_shows_error_not_success(client, seeded_db, brevo_stub):
    brevo_stub.status = 401
    resp = _post(client)
    assert resp.status_code == 502
    body = resp.json()
    assert body == {'ok': False, 'message': CONTACT_FAILURE_MESSAGE}
    assert 'Thank you' not in body['message']
    saved = ContactMessage.objects.get()
    assert saved.email_sent is False
    assert 'HTTP 401' in saved.email_error


@pytest.mark.django_db
def test_brevo_timeout_returns_friendly_error_quickly(client, seeded_db, brevo_stub):
    brevo_stub.delay = 5  # longer than BREVO_TIMEOUT_SECONDS (2 in the fixture)
    started = time.monotonic()
    resp = _post(client)
    assert time.monotonic() - started < 4.5
    assert resp.status_code == 502
    assert resp.json()['ok'] is False
    assert ContactMessage.objects.get().email_sent is False


@pytest.mark.django_db
def test_missing_api_key_fails_without_calling_brevo(client, seeded_db, brevo_stub, settings):
    settings.BREVO_API_KEY = ''
    resp = _post(client)
    assert resp.status_code == 502
    assert resp.json()['ok'] is False
    assert brevo_stub.requests == []
    assert 'BREVO_API_KEY' in ContactMessage.objects.get().email_error


@pytest.mark.django_db
def test_brevo_response_without_message_id_is_a_failure(client, seeded_db, brevo_stub):
    brevo_stub.response_body = {}
    resp = _post(client)
    assert resp.status_code == 502
    assert ContactMessage.objects.get().email_sent is False


@pytest.mark.django_db
def test_validation_errors_are_json_serialisable_and_readable(client, seeded_db, brevo_stub):
    resp = _post(client, {**PAYLOAD, 'email': 'not-an-email', 'name': ''})
    assert resp.status_code == 400
    body = resp.json()
    assert body['ok'] is False
    assert body['errors']['email'][0]['message']
    assert body['errors']['name'][0]['message']
    assert brevo_stub.requests == []
    assert ContactMessage.objects.count() == 0


@pytest.mark.django_db
def test_failed_send_can_be_retried_successfully(client, seeded_db, brevo_stub):
    brevo_stub.status = 500
    assert _post(client).status_code == 502
    brevo_stub.status = 201
    retry = _post(client)
    assert retry.status_code == 201
    assert retry.json()['message'] == EXACT_THANK_YOU
    assert ContactMessage.objects.filter(email_sent=True).count() == 1


@pytest.mark.django_db
def test_drf_endpoint_reports_failure_with_502(client, seeded_db, brevo_stub):
    brevo_stub.status = 401
    resp = client.post(reverse('portfolio:api_contact_submit'), data=PAYLOAD, content_type='application/json')
    assert resp.status_code == 502
    assert resp.json()['detail'] == CONTACT_FAILURE_MESSAGE


@pytest.mark.django_db
def test_drf_endpoint_success_returns_201(client, seeded_db, brevo_stub):
    cache.clear()
    resp = client.post(reverse('portfolio:api_contact_submit'), data=PAYLOAD, content_type='application/json')
    assert resp.status_code == 201
    assert resp.json()['detail'] == EXACT_THANK_YOU


@pytest.mark.django_db
def test_non_ajax_failure_redirects_with_error_not_success(client, seeded_db, brevo_stub):
    brevo_stub.status = 401
    resp = client.post(reverse('portfolio:home'), data=PAYLOAD, follow=True)
    text = resp.content.decode()
    assert CONTACT_FAILURE_MESSAGE in text
    assert 'Have a wonderful day!' not in text
