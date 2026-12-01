"""Without JavaScript the contact form posts normally; the result must appear inside the form,
below the Send Message button, and never in the site-wide notice at the top of the page."""
import pytest
from django.urls import reverse

from portfolio.services import CONTACT_FAILURE_MESSAGE

PAYLOAD = {
    'name': 'Alex Recruiter',
    'email': 'alex@example.org',
    'subject': 'Senior Full-Stack Role',
    'message': 'Hello Faith, we would love to discuss an engineering opportunity with you.',
    'website': '',
}


def _messages_block(text):
    """Return the part of the page that holds the in-form result (the block after the button)."""
    start = text.index('id="contact-form-messages"')
    return text[start:text.index('</form>', start)]


@pytest.mark.django_db
def test_nojs_success_message_shows_inside_form_below_button(client, seeded_db, brevo_stub):
    resp = client.post(reverse('portfolio:home'), data=PAYLOAD, follow=True)
    text = resp.content.decode()

    assert 'Thank you for reaching out!' in text
    assert 'is-success' in _messages_block(text)
    # Below the button, inside the form.
    assert text.index('contact-submit-btn') < text.index('id="contact-form-messages"') < text.index('</form>')
    # Not in the site-wide notice at the top of the page.
    assert 'flash-stack' not in text


@pytest.mark.django_db
def test_nojs_failure_message_shows_inside_form_below_button(client, seeded_db, brevo_stub):
    brevo_stub.status = 401
    resp = client.post(reverse('portfolio:home'), data=PAYLOAD, follow=True)
    text = resp.content.decode()

    assert CONTACT_FAILURE_MESSAGE in text
    assert 'is-error' in _messages_block(text)
    assert text.index('contact-submit-btn') < text.index('id="contact-form-messages"') < text.index('</form>')
    assert 'flash-stack' not in text


@pytest.mark.django_db
def test_nojs_redirect_points_at_the_message(client, seeded_db, brevo_stub):
    resp = client.post(reverse('portfolio:home'), data=PAYLOAD)
    assert resp.status_code == 302
    assert resp['Location'].endswith('/#contact-form-messages')


@pytest.mark.django_db
def test_message_is_shown_only_once(client, seeded_db, brevo_stub):
    client.post(reverse('portfolio:home'), data=PAYLOAD, follow=True)
    again = client.get(reverse('portfolio:home')).content.decode()
    assert 'id="contact-form-messages"' not in again
