from django.db.models import Q
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .forms import ContactForm
from .models import Project, PublishStatus, SiteSettings
from .serializers import ProjectSerializer
from .services import contact_block, process_contact_submission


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
        site_settings = SiteSettings.objects.filter(is_active=True).order_by('-updated_at').first()
        blocked = contact_block(request, site_settings)
        if blocked:
            err, code = blocked
            return Response({'detail': err}, status=code)

        form = ContactForm(data=request.data)
        if not form.is_valid():
            return Response(
                {'detail': 'Please correct the highlighted fields.', 'errors': form.errors.get_json_data()},
                status=status.HTTP_400_BAD_REQUEST,
            )

        _, sent, message = process_contact_submission(form.cleaned_data, request)
        if not sent:
            return Response({'detail': message}, status=status.HTTP_502_BAD_GATEWAY)
        return Response({'detail': message}, status=status.HTTP_201_CREATED)
