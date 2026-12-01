"""Regression tests for the security, deployment and email hardening pass."""
import pytest
from django.core.management import call_command
from django.urls import reverse

from portfolio.models import ProjectCategory, SiteSettings
from portfolio.services import get_client_ip

PAYLOAD = {
    'name': 'Alex Recruiter',
    'email': 'alex@example.org',
    'subject': 'Senior Full-Stack Role',
    'message': 'Hello Faith, we would love to discuss an engineering opportunity with you.',
    'website': '',
}


def _post_home(client, data=None, xff=None):
    headers = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
    if xff is not None:
        headers['HTTP_X_FORWARDED_FOR'] = xff
    return client.post(reverse('portfolio:home'), data=data or PAYLOAD, **headers)


def test_client_ip_uses_right_most_forwarded_entry():
    class Req:
        META = {'HTTP_X_FORWARDED_FOR': 'spoofed-by-visitor, 203.0.113.9'}

    assert get_client_ip(Req()) == '203.0.113.9'


@pytest.mark.django_db
def test_rate_limit_cannot_be_bypassed_by_forging_forwarded_for(client, seeded_db, brevo_stub):
    # Five sends from the same real client, each with a different forged left-most address.
    for i in range(5):
        resp = _post_home(client, xff=f'10.0.0.{i}, 203.0.113.9')
        assert resp.status_code == 201, resp.content
    blocked = _post_home(client, xff='10.9.9.9, 203.0.113.9')
    assert blocked.status_code == 429
    assert 'Too many messages' in blocked.json()['message']


@pytest.mark.django_db
def test_contact_api_respects_disabled_form(client, seeded_db, brevo_stub):
    SiteSettings.objects.update(contact_form_enabled=False)
    resp = client.post(reverse('portfolio:api_contact_submit'), data=PAYLOAD, content_type='application/json')
    assert resp.status_code == 403
    assert brevo_stub.requests == []


@pytest.mark.django_db
def test_notification_html_escapes_visitor_input(client, seeded_db, brevo_stub):
    evil = dict(PAYLOAD, name='<script>alert(1)</script>', message='<img src=x onerror=alert(1)>\nline two')
    assert _post_home(client, data=evil).status_code == 201
    payload = brevo_stub.requests[-1][1]
    assert '<script>' not in payload['htmlContent']
    assert '&lt;script&gt;' in payload['htmlContent']
    assert '&lt;img src=x' in payload['htmlContent']
    assert '<br>' in payload['htmlContent']
    assert payload['textContent'].startswith('New portfolio inquiry from <script>')
    assert payload['replyTo']['email'] == 'alex@example.org'


@pytest.mark.django_db
def test_seed_keeps_admin_edits_to_categories(seeded_db):
    cat = ProjectCategory.objects.get(slug='graphic-design')
    cat.name = 'Brand Graphics'
    cat.is_visible = False
    cat.save()

    call_command('seed_portfolio')  # what a Render deploy runs

    cat.refresh_from_db()
    assert cat.name == 'Brand Graphics'
    assert cat.is_visible is False


@pytest.mark.django_db
def test_seed_reset_restores_category_defaults(seeded_db):
    ProjectCategory.objects.filter(slug='graphic-design').update(name='Changed')
    call_command('seed_portfolio', reset=True)
    assert ProjectCategory.objects.get(slug='graphic-design').name == 'Graphic Design'


@pytest.mark.django_db
def test_homepage_has_canonical_url_without_query_string(client, seeded_db):
    text = client.get(reverse('portfolio:home') + '?category=design').content.decode()
    assert '<link rel="canonical" href="https://faith-akiror-portfolio.onrender.com/">' in text
    assert 'property="og:url" content="https://faith-akiror-portfolio.onrender.com/"' in text


def test_proxy_ssl_header_is_configured(settings):
    assert settings.SECURE_PROXY_SSL_HEADER == ('HTTP_X_FORWARDED_PROTO', 'https')


def test_scripts_are_deferred(client, db):
    text = client.get('/').content.decode()
    assert 'vendor/lucide.min.js" defer' in text
    assert 'js/main.js" defer' in text
