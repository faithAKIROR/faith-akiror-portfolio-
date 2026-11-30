from django.db.models import Q
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .forms import ContactForm
from .models import Project, PublishStatus, SiteSettings
from .serializers import ProjectSerializer
from .services import (
    CONTACT_DELIVERY_ERROR,
    get_contact_success_message,
    is_contact_rate_limited,
    process_contact_submission,
)


class ProjectListAPIView(generics.ListAPIView):
    """Public read-only API endpoint for filtering published portfolio projects."""

    serializer_class = ProjectSerializer

    def get_queryset(self):
        qs = (
            Project.objects.filter(status=PublishStatus.PUBLISHED, is_visible=True)
            .select_related('primary_category')
            .prefetch_related('categories', 'media_items')
        )
        category_slug = self.request.query_params.get('category', '').strip()
        if category_slug and category_slug != 'all':
            qs = qs.filter(
                Q(primary_category__slug=category_slug) | Q(categories__slug=category_slug)
            ).distinct()
        if self.request.query_params.get('design_only') == '1':
            qs = qs.filter(is_design_showcase=True)
        return qs


class ProjectDetailAPIView(generics.RetrieveAPIView):
    """Public read-only API endpoint for a single published project."""

    serializer_class = ProjectSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        return (
            Project.objects.filter(status=PublishStatus.PUBLISHED, is_visible=True)
            .select_related('primary_category')
            .prefetch_related('categories', 'media_items')
        )


class ContactSubmitAPIView(APIView):
    """Validated DRF endpoint for asynchronous contact form submissions."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'contact'

    def post(self, request, *args, **kwargs):
        site_settings = SiteSettings.objects.filter(is_active=True).first()
        if site_settings and not site_settings.contact_form_enabled:
            return Response(
                {'detail': 'The contact form is currently disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if is_contact_rate_limited(request):
            return Response(
                {'detail': 'Too many messages sent recently. Please wait a few minutes and try again.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        form = ContactForm(data=request.data)
        if not form.is_valid():
            return Response(
                {'detail': 'Please correct the highlighted fields.', 'errors': form.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        _, delivered = process_contact_submission(form.cleaned_data, request)
        if not delivered:
            return Response(
                {'ok': False, 'detail': CONTACT_DELIVERY_ERROR},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        return Response(
            {'ok': True, 'detail': get_contact_success_message()},
            status=status.HTTP_201_CREATED,
        )
