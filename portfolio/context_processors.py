from django.conf import settings
from django.db import OperationalError, ProgrammingError
from django.templatetags.static import static

from .models import CVDocument, NavigationItem, SiteSettings, SocialLink
from .services import CONTACT_TAG


def portfolio_globals(request):
    """Provide global CMS settings, navigation, CV state, and ready social links."""
    try:
        site_settings = SiteSettings.objects.filter(is_active=True).order_by('-updated_at').first()
        nav_items = list(NavigationItem.objects.filter(is_visible=True))
        social_links = [
            link for link in SocialLink.objects.filter(is_visible=True)
            if link.is_ready
        ]
        cv_document = CVDocument.objects.filter(is_active=True).order_by('-updated_at').first()
    except (OperationalError, ProgrammingError):
        site_settings = None
        nav_items = []
        social_links = []
        cv_document = None

    # Share preview image: the CMS upload when there is one, otherwise the bundled 1200x630 default.
    og_path = site_settings.og_image.url if site_settings and site_settings.og_image else static('img/og-share.png')

    return {
        'og_image_url': request.build_absolute_uri(og_path),
        'canonical_url': f'{settings.SITE_URL}{request.path}',
        'site_settings': site_settings,
        'nav_items': nav_items,
        'global_social_links': social_links,
        'cv_document': cv_document,
        'admin_url': f'/{settings.ADMIN_URL}',
    }


def flash_messages(request):
    """Split pending Django messages: contact-form results stay in the form, the rest go to the site-wide notice."""
    from django.contrib.messages import get_messages


    site_messages = []
    contact_messages = []
    for message in get_messages(request):  # iterating marks them as shown
        if CONTACT_TAG in (message.extra_tags or '').split():
            contact_messages.append(message)
        else:
            site_messages.append(message)
    return {'flash_site_messages': site_messages, 'flash_contact_messages': contact_messages}
