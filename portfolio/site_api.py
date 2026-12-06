"""Read-only content API for the Lovable frontend.

GET /api/v1/site/  -> every piece of published CMS content the public portfolio renders.
Mirrors the queries in views.home / context_processors so admin edits show up unchanged.
"""
import re

from django.db.models import Prefetch
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_GET

from .models import (
    AboutHighlight,
    AboutSection,
    AnimatedTitle,
    CVDocument,
    EducationCertification,
    Experience,
    HeroSection,
    NavigationItem,
    PageSection,
    Project,
    ProjectCategory,
    ProjectMedia,
    PublishStatus,
    SiteSettings,
    Skill,
    SkillCategory,
    SocialLink,
)

PUBLISHED = {'status': PublishStatus.PUBLISHED, 'is_visible': True}

# Technology icons come from Simple Icons (brand logos) served by jsDelivr.
# Pinned version so an upstream change cannot silently alter the site.
# Names without a matching icon get icon_url=None; the frontend shows a generic icon.
SIMPLE_ICONS_CDN = 'https://cdn.jsdelivr.net/npm/simple-icons@14/icons'
_ICON_SYMBOLS = (('+', 'plus'), ('#', 'sharp'), ('.', 'dot'))


def _icon_slug(name):
    """Simple Icons file name for a technology: 'Node.js' -> 'nodedotjs', 'C++' -> 'cplusplus'."""
    text = name.lower()
    for symbol, word in _ICON_SYMBOLS:
        text = text.replace(symbol, word)
    return re.sub(r'[^a-z0-9]', '', text)


def _tech_items(names):
    """Ordered, de-duplicated (case-insensitive) technology objects."""
    items, seen = [], set()
    for name in names:
        if not name:
            continue
        key = name.casefold()
        if key in seen:
            continue
        seen.add(key)
        slug = _icon_slug(name)
        items.append({
            'name': name,
            'icon_slug': slug or None,
            'icon_url': f'{SIMPLE_ICONS_CDN}/{slug}.svg' if slug else None,
        })
    return items


def _file_url(request, f):
    try:
        return request.build_absolute_uri(f.url) if f else None
    except ValueError:
        return None


def _cat(c):
    return {'name': c.name, 'slug': c.slug, 'description': c.description} if c else None


def _project(request, p):
    media = [
        {
            'title': m.title, 'caption': m.caption, 'media_type': m.media_type,
            'media_type_display': m.get_media_type_display(), 'image_url': _file_url(request, m.image),
        }
        for m in p.media_items.all() if m.image
    ]
    return {
        'name': p.name, 'slug': p.slug,
        'short_description': p.short_description, 'detailed_description': p.detailed_description,
        'primary_category': _cat(p.primary_category),
        'category_slugs': list(p.all_category_slugs), 'category_names': list(p.all_category_names),
        'technologies': list(p.technologies_list),
        'technology_items': _tech_items(p.technologies_list),
        'project_status': p.project_status, 'status_display': p.get_project_status_display(),
        'cover_image_url': _file_url(request, p.cover_image), 'cover_alt': p.cover_alt,
        'github_url': p.github_url, 'live_demo_url': p.live_demo_url, 'figma_url': p.figma_url,
        'is_design_showcase': p.is_design_showcase, 'device_frame': p.device_frame,
        'problem_statement': p.problem_statement, 'design_process': p.design_process,
        'design_solution': p.design_solution, 'case_study': p.case_study,
        'is_featured': p.is_featured, 'display_order': p.display_order,
        'detail_url': request.build_absolute_uri(p.get_absolute_url()),
        'media': media,
    }


def _exp(request, e):
    return {
        'job_title': e.job_title, 'company': e.company, 'location': e.location,
        'date_range': e.date_range_display, 'employment_type_display': e.get_employment_type_display(),
        'company_logo_url': _file_url(request, e.company_logo),
        'summary': e.summary, 'responsibilities': list(e.responsibilities_list),
        'achievements': list(e.achievements_list), 'technologies': list(e.technologies_list),
        'technology_items': _tech_items(e.technologies_list),
    }


def _edu(request, e):
    return {
        'entry_type_display': e.get_entry_type_display(), 'qualification': e.qualification,
        'institution': e.institution, 'course': e.course, 'date_label': e.date_label,
        'description': e.description, 'certificate_url': _file_url(request, e.certificate_file),
    }


@require_GET
def site_content(request):
    s = SiteSettings.objects.filter(is_active=True).order_by('-updated_at').first()
    hero = HeroSection.objects.filter(is_active=True).order_by('-updated_at').first()
    about = AboutSection.objects.filter(is_active=True).order_by('-updated_at').first()
    cv = CVDocument.objects.filter(is_active=True).order_by('-updated_at').first()

    projects = (
        Project.objects.filter(**PUBLISHED).select_related('primary_category')
        .prefetch_related('categories', Prefetch('media_items', queryset=ProjectMedia.objects.filter(is_visible=True)))
        # Featured first, then the CMS display order. One list, no duplicates.
        .order_by('-is_featured', 'display_order', '-updated_at', 'id')
    )
    edu = EducationCertification.objects.filter(**PUBLISHED)
    exps = Experience.objects.filter(**PUBLISHED)

    data = {
        'settings': s and {
            'full_name': s.full_name, 'professional_title': s.professional_title, 'location': s.location,
            'brand_statement': s.brand_statement, 'monogram': s.monogram,
            'logo_url': _file_url(request, s.logo), 'favicon_url': _file_url(request, s.favicon),
            'primary_color': s.primary_color, 'accent_color': s.accent_color,
            'dark_surface_color': s.dark_surface_color, 'light_surface_color': s.light_surface_color,
            'meta_title': s.meta_title, 'meta_description': s.meta_description,
            'og_image_url': _file_url(request, s.og_image),
            'footer_tagline': s.footer_tagline, 'footer_note': s.footer_note, 'copyright_text': s.copyright_text,
            'contact_email': s.contact_email, 'whatsapp_number': s.whatsapp_number,
            'whatsapp_url': s.whatsapp_clean_url,
            'contact_form_enabled': s.contact_form_enabled, 'contact_success_message': s.contact_success_message,
        },
        'nav': [
            {'label': n.label, 'href': n.href, 'open_in_new_tab': n.open_in_new_tab}
            for n in NavigationItem.objects.filter(is_visible=True)
        ],
        'sections': [
            {'key': x.key, 'eyebrow': x.eyebrow, 'heading': x.heading, 'subheading': x.subheading,
             'description': x.description}
            for x in PageSection.objects.filter(is_visible=True)
        ],
        'hero': hero and {
            'greeting': hero.greeting, 'headline': hero.headline, 'introduction': hero.introduction,
            'portrait_url': _file_url(request, hero.portrait), 'portrait_alt': hero.portrait_alt,
            'background_image_url': _file_url(request, hero.background_image),
            'animation_type': hero.animation_type, 'animation_speed_ms': hero.animation_speed_ms,
            'animation_pause_ms': hero.animation_pause_ms,
            'enable_background_animation': hero.enable_background_animation,
            'primary_button_text': hero.primary_button_text, 'primary_button_link': hero.primary_button_link,
            'show_primary_button': hero.show_primary_button,
            'secondary_button_text': hero.secondary_button_text, 'show_secondary_button': hero.show_secondary_button,
            'show_social_links': hero.show_social_links,
        },
        'animated_titles': list(AnimatedTitle.objects.filter(is_visible=True).values_list('title', flat=True)),
        'cv': {
            'visible': bool(cv and cv.is_visible), 'available': bool(cv and cv.is_visible and cv.is_available),
            'button_label': (cv.button_label if cv else '') or 'Download My CV',
            'unavailable_message': (cv.unavailable_message if cv else '') or '',
            'download_url': request.build_absolute_uri(reverse('portfolio:cv_download')),
        } if cv else None,
        'about': about and {
            'heading': about.heading, 'lead_statement': about.lead_statement,
            'paragraphs': list(about.biography_paragraphs), 'hr_transition_story': about.hr_transition_story,
            'brand_statement': about.brand_statement, 'portrait_url': _file_url(request, about.portrait),
            'portrait_alt': about.portrait_alt,
        },
        'about_highlights': [
            {'title': h.title, 'description': h.description, 'icon_name': h.icon_name}
            for h in AboutHighlight.objects.filter(is_visible=True)
        ],
        'work_experiences': [_exp(request, e) for e in exps.filter(track=Experience.Track.WORK)],
        'dev_experiences': [_exp(request, e) for e in exps.filter(track=Experience.Track.DEVELOPMENT)],
        'categories': [_cat(c) for c in ProjectCategory.objects.filter(is_visible=True)],
        'projects': [_project(request, p) for p in projects],
        'skill_categories': [
            {'name': c.name, 'description': c.description, 'icon_name': c.icon_name,
             'skills': [{'name': k.name, 'description': k.description, 'icon_name': k.icon_name} for k in c.skills.all()]}
            for c in SkillCategory.objects.filter(is_visible=True).prefetch_related(
                Prefetch('skills', queryset=Skill.objects.filter(is_visible=True)))
        ],
        'completed_education': [_edu(request, e) for e in edu.filter(
            completion_status=EducationCertification.CompletionStatus.COMPLETED)],
        'ongoing_education': [_edu(request, e) for e in edu.filter(
            completion_status=EducationCertification.CompletionStatus.ONGOING)],
        'social_links': [
            {'label': link.label, 'url': link.url, 'icon_name': link.icon_name}
            for link in SocialLink.objects.filter(is_visible=True) if link.is_ready
        ],
    }
    response = JsonResponse(data, json_dumps_params={'ensure_ascii': False})
    response['Cache-Control'] = 'no-store'
    return response
