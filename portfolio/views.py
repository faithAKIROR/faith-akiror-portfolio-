from django.contrib import messages
from django.db.models import Prefetch, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET

from .forms import ContactForm
from .models import (
    AboutHighlight,
    AboutSection,
    AnimatedTitle,
    CVDocument,
    EducationCertification,
    Experience,
    HeroSection,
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

# Contact-form results sent without JavaScript are tagged so the page shows them
# inside the form (below the Send Message button) instead of in the site-wide notice.
CONTACT_TAG = 'contact'
CONTACT_MESSAGES_URL = '/#contact-form-messages'
from .services import is_contact_rate_limited, process_contact_submission


def _is_preview_mode(request) -> bool:
    return (
        request.GET.get('preview') == '1'
        and request.user.is_authenticated
        and request.user.is_staff
    )


def _published_filter(preview: bool) -> dict:
    if preview:
        return {}
    return {'status': PublishStatus.PUBLISHED, 'is_visible': True}


def home(request):
    """Render the full database-driven portfolio page and handle contact POSTs."""
    preview = _is_preview_mode(request)
    pub_filter = _published_filter(preview)

    site_settings = SiteSettings.objects.filter(is_active=True).order_by('-updated_at').first()
    hero = HeroSection.objects.filter(is_active=True).order_by('-updated_at').first()
    animated_titles = list(
        AnimatedTitle.objects.filter(is_visible=True).values_list('title', flat=True)
    )
    about = AboutSection.objects.filter(is_active=True).order_by('-updated_at').first()
    about_highlights = AboutHighlight.objects.filter(is_visible=True)

    experiences_qs = Experience.objects.filter(**pub_filter)
    work_experiences = experiences_qs.filter(track=Experience.Track.WORK)
    dev_experiences = experiences_qs.filter(track=Experience.Track.DEVELOPMENT)

    categories = ProjectCategory.objects.filter(is_visible=True)
    selected_category = request.GET.get('category', 'all').strip()

    projects_qs = (
        Project.objects.filter(**pub_filter)
        .select_related('primary_category')
        .prefetch_related(
            'categories',
            Prefetch('media_items', queryset=ProjectMedia.objects.filter(is_visible=True)),
        )
    )

    if selected_category and selected_category != 'all':
        filtered_projects = projects_qs.filter(
            Q(primary_category__slug=selected_category) | Q(categories__slug=selected_category)
        ).distinct()
    else:
        filtered_projects = projects_qs

    design_projects = projects_qs.filter(is_design_showcase=True)

    skill_categories = SkillCategory.objects.filter(is_visible=True).prefetch_related(
        Prefetch('skills', queryset=Skill.objects.filter(is_visible=True))
    )

    education_qs = EducationCertification.objects.filter(**pub_filter)
    completed_education = education_qs.filter(
        completion_status=EducationCertification.CompletionStatus.COMPLETED
    )
    ongoing_education = education_qs.filter(
        completion_status=EducationCertification.CompletionStatus.ONGOING
    )

    social_links = [
        link for link in SocialLink.objects.filter(is_visible=True)
        if link.is_ready
    ]

    page_sections = list(PageSection.objects.all() if preview else PageSection.objects.filter(is_visible=True))
    sections_map = {sec.key: sec for sec in page_sections}

    # Contact Form handling
    contact_form = ContactForm()
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    if request.method == 'POST':
        if site_settings and not site_settings.contact_form_enabled:
            err = 'The contact form is currently disabled.'
            if is_ajax:
                return JsonResponse({'ok': False, 'message': err}, status=403)
            messages.error(request, err, extra_tags=CONTACT_TAG)
            return redirect(CONTACT_MESSAGES_URL)

        if is_contact_rate_limited(request):
            err = 'Too many messages sent recently. Please wait a few minutes before sending another message.'
            if is_ajax:
                return JsonResponse({'ok': False, 'message': err}, status=429)
            messages.error(request, err, extra_tags=CONTACT_TAG)
            return redirect(CONTACT_MESSAGES_URL)

        contact_form = ContactForm(request.POST)
        if contact_form.is_valid():
            _, sent, reply = process_contact_submission(contact_form.cleaned_data, request)
            if is_ajax:
                if sent:
                    return JsonResponse({'ok': True, 'message': reply}, status=201)
                return JsonResponse({'ok': False, 'message': reply}, status=502)
            if sent:
                messages.success(request, reply, extra_tags=CONTACT_TAG)
            else:
                messages.error(request, reply, extra_tags=CONTACT_TAG)
            return redirect(CONTACT_MESSAGES_URL)

        if is_ajax:
            return JsonResponse(
                {
                    'ok': False,
                    'message': 'Please correct the highlighted fields.',
                    'errors': contact_form.errors.get_json_data(),
                },
                status=400,
            )
        messages.error(
            request,
            'Please check the highlighted fields in the contact form and try again.',
            extra_tags=CONTACT_TAG,
        )

    # Build Person JSON-LD structured data cleanly in Python
    structured_data = {
        '@context': 'https://schema.org',
        '@type': 'Person',
        'name': site_settings.full_name if site_settings else 'Faith Akiror',
        'jobTitle': site_settings.professional_title if site_settings else 'Full-Stack Developer | UI/UX Designer | Graphic Designer',
        'description': site_settings.brand_statement if site_settings else '',
        'address': {
            '@type': 'PostalAddress',
            'addressCountry': site_settings.location if site_settings else 'Uganda',
        },
        'sameAs': [
            link.url for link in social_links
            if link.url.startswith('http://') or link.url.startswith('https://')
        ],
    }

    context = {
        'site_settings': site_settings,
        'preview_mode': preview,
        'hero': hero,
        'animated_titles': animated_titles,
        'about': about,
        'about_highlights': about_highlights,
        'work_experiences': work_experiences,
        'dev_experiences': dev_experiences,
        'project_categories': categories,
        'selected_category': selected_category,
        'projects': filtered_projects,
        'design_projects': design_projects,
        'skill_categories': skill_categories,
        'completed_education': completed_education,
        'ongoing_education': ongoing_education,
        'social_links': social_links,
        'page_sections': page_sections,
        'sections_map': sections_map,
        'contact_form': contact_form,
        'structured_data': structured_data,
    }
    return render(request, 'portfolio/home.html', context)


def project_detail(request, slug: str):
    """Render a dedicated case study / project detail page with gallery and mockups."""
    preview = _is_preview_mode(request)
    qs = (
        Project.objects.select_related('primary_category')
        .prefetch_related(
            'categories',
            Prefetch('media_items', queryset=ProjectMedia.objects.filter(is_visible=True)),
        )
    )
    if not preview:
        qs = qs.filter(status=PublishStatus.PUBLISHED, is_visible=True)

    project = get_object_or_404(qs, slug=slug)
    related_projects = (
        Project.objects.filter(status=PublishStatus.PUBLISHED, is_visible=True)
        .exclude(pk=project.pk)
        .select_related('primary_category')[:3]
    )

    structured_data = {
        '@context': 'https://schema.org',
        '@type': 'CreativeWork',
        'name': project.name,
        'description': project.short_description,
        'creator': {
            '@type': 'Person',
            'name': 'Faith Akiror',
        },
    }

    return render(
        request,
        'portfolio/project_detail.html',
        {
            'preview_mode': preview,
            'project': project,
            'related_projects': related_projects,
            'structured_data': structured_data,
        },
    )


@require_GET
def cv_download(request):
    """Serve the real uploaded CV PDF with strict existence checks and safe headers."""
    cv_doc = CVDocument.objects.filter(is_active=True).order_by('-updated_at').first()

    if not cv_doc or not cv_doc.is_visible or not cv_doc.is_available:
        unavailable_message = (
            cv_doc.unavailable_message
            if cv_doc and cv_doc.unavailable_message
            else 'My CV PDF is currently unavailable. Please check back soon or reach out through the contact form.'
        )
        return render(
            request,
            'portfolio/cv_unavailable.html',
            {'unavailable_message': unavailable_message},
            status=404,
        )

    try:
        file_handle = cv_doc.cv_file.open('rb')
    except OSError as exc:
        raise Http404('CV file could not be opened.') from exc

    response = FileResponse(
        file_handle,
        as_attachment=True,
        filename=cv_doc.safe_download_filename,
        content_type='application/pdf',
    )
    response['X-Content-Type-Options'] = 'nosniff'
    response['Cache-Control'] = 'no-store, must-revalidate'
    return response


@require_GET
def robots_txt(request):
    """Serve robots.txt pointing search engines to the dynamic sitemap."""
    sitemap_url = request.build_absolute_uri('/sitemap.xml')
    return render(
        request,
        'portfolio/robots.txt',
        {'sitemap_url': sitemap_url},
        content_type='text/plain',
    )


def custom_404(request, exception):
    return render(request, '404.html', status=404)


def custom_500(request):
    return render(request, '500.html', status=500)
