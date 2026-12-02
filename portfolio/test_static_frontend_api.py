"""The public frontend on Netlify calls the JSON API on Render.

Checks: CORS is only opened for /api/ and only for configured origins, and the
contact API answers the same {'ok', 'message', 'errors'} shape the page script uses.
"""
import pytest
from django.test import override_settings

from portfolio.services import CONTACT_FAILURE_MESSAGE

NETLIFY = 'https://faith-test.netlify.app'
PAYLOAD = {
    'name': 'Alex Recruiter',
    'email': 'alex@example.org',
    'subject': 'Senior Full-Stack Role',
    'message': 'Hello Faith, we would love to discuss an engineering opportunity with you.',
    'website': '',
}


@override_settings(CORS_ALLOWED_ORIGINS=[NETLIFY])
@pytest.mark.django_db
def test_api_allows_configured_netlify_origin(client, seeded_db):
    resp = client.get('/api/v1/projects/', HTTP_ORIGIN=NETLIFY)
    assert resp.status_code == 200
    assert resp['Access-Control-Allow-Origin'] == NETLIFY


@override_settings(CORS_ALLOWED_ORIGINS=[NETLIFY])
@pytest.mark.django_db
def test_api_rejects_unknown_origin(client, seeded_db):
    resp = client.get('/api/v1/projects/', HTTP_ORIGIN='https://evil.example')
    assert 'Access-Control-Allow-Origin' not in resp


@override_settings(CORS_ALLOWED_ORIGINS=[NETLIFY])
@pytest.mark.django_db
def test_cors_not_applied_outside_api(client, seeded_db):
    resp = client.get('/', HTTP_ORIGIN=NETLIFY)
    assert 'Access-Control-Allow-Origin' not in resp


@override_settings(CORS_ALLOWED_ORIGINS=[NETLIFY])
@pytest.mark.django_db
def test_contact_preflight_allowed_for_netlify(client, seeded_db):
    resp = client.options(
        '/api/v1/contact/',
        HTTP_ORIGIN=NETLIFY,
        HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST',
    )
    assert resp.status_code == 200
    assert resp['Access-Control-Allow-Origin'] == NETLIFY
    assert 'POST' in resp['Access-Control-Allow-Methods']


@override_settings(CORS_ALLOWED_ORIGINS=[NETLIFY])
@pytest.mark.django_db
def test_contact_api_success_shape(client, seeded_db, brevo_stub):
    resp = client.post('/api/v1/contact/', data=PAYLOAD, HTTP_ORIGIN=NETLIFY)
    body = resp.json()
    assert resp.status_code == 201
    assert body['ok'] is True
    assert 'Thank you for reaching out!' in body['message']
    assert body['detail'] == body['message']


@pytest.mark.django_db
def test_contact_api_validation_shape(client, seeded_db):
    resp = client.post('/api/v1/contact/', data={'name': ''})
    body = resp.json()
    assert resp.status_code == 400
    assert body['ok'] is False
    assert 'name' in body['errors']
    assert body['message'] == 'Please correct the highlighted fields.'


@pytest.mark.django_db
def test_contact_api_failure_shape(client, seeded_db, brevo_stub):
    brevo_stub.status = 401
    resp = client.post('/api/v1/contact/', data=PAYLOAD)
    body = resp.json()
    assert resp.status_code == 502
    assert body['ok'] is False
    assert body['message'] == CONTACT_FAILURE_MESSAGE


@pytest.mark.django_db
def test_contact_api_ignores_logged_in_session_csrf(client, seeded_db, brevo_stub, django_user_model):
    """A logged-in admin's session must not make public contact submissions fail with CSRF."""
    from django.test import Client

    user = django_user_model.objects.create_user('staff', 'staff@example.org', 'pw-test-123', is_staff=True)
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(user)
    resp = strict.post('/api/v1/contact/', data=PAYLOAD)
    assert resp.status_code == 201
