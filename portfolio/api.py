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
    """Validated DRF endpoint for asynchronous contact form submissions.

    Answers the same JSON shape as the AJAX branch of the HTML form view
    ({'ok', 'message', 'errors'}) so the static frontend on Netlify and the
    Django page on Render share one contract. 'detail' is kept for DRF clients.
    """

    # Public, anonymous form: no session auth, so a logged-in admin's cookie
    # cannot trigger CSRF rejections. Protection is the rate limiter and validation.
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'contact'

    @staticmethod
    def _reply(ok, message, code, errors=None):
        body = {'ok': ok, 'message': message, 'detail': message}
        if errors is not None:
            body['errors'] = errors
        return Response(body, status=code)

    def post(self, request, *args, **kwargs):
        site_settings = SiteSettings.objects.filter(is_active=True).order_by('-updated_at').first()
        blocked = contact_block(request, site_settings)
        if blocked:
            err, code = blocked
            return self._reply(False, err, code)

        form = ContactForm(data=request.data)
        if not form.is_valid():
            return self._reply(
                False,
                'Please correct the highlighted fields.',
                status.HTTP_400_BAD_REQUEST,
                errors=form.errors.get_json_data(),
            )

        _, sent, message = process_contact_submission(form.cleaned_data, request)
        if not sent:
            return self._reply(False, message, status.HTTP_502_BAD_GATEWAY)
        return self._reply(True, message, status.HTTP_201_CREATED)
