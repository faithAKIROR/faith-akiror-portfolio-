import os

from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .validators import (
    sanitize_svg_bytes,
    validate_favicon_file,
    validate_hex_color,
    validate_image_size,
    validate_logo_file,
    validate_pdf_file,
)


class PublishStatus(models.TextChoices):
    PUBLISHED = 'published', 'Published'
    DRAFT = 'draft', 'Draft'


def _split_lines(raw_text: str) -> list[str]:
    if not raw_text:
        return []
    items = []
    for line in raw_text.splitlines():
        cleaned = line.strip().lstrip('-•* ').strip()
        if cleaned:
            items.append(cleaned)
    return items


def _split_csv(raw_text: str) -> list[str]:
    if not raw_text:
        return []
    return [item.strip() for item in raw_text.split(',') if item.strip()]


class SiteSettings(models.Model):
    """Global portfolio identity, branding, SEO, footer, and contact configuration."""

    full_name = models.CharField(max_length=120, default='Faith Akiror')
    professional_title = models.CharField(
        max_length=200,
        default='Full-Stack Developer | UI/UX Designer | Graphic Designer',
    )
    location = models.CharField(max_length=120, default='Uganda')
    brand_statement = models.CharField(
        max_length=280,
        default='Building meaningful digital experiences through technology, design, and purpose.',
    )
    monogram = models.CharField(max_length=6, default='FA')
    logo = models.ImageField(
        upload_to='branding/',
        blank=True,
        null=True,
        validators=[validate_logo_file],
        help_text='Optional brand logo: PNG, JPG, WebP, or SVG (SVG is cleaned on upload). Leave empty to show the monogram.',
    )
    favicon = models.FileField(
        upload_to='branding/',
        blank=True,
        null=True,
        validators=[validate_favicon_file],
        help_text='Upload .ico, .png, .svg, or .webp favicon.',
    )

    # Editable Brand Colors
    primary_color = models.CharField(
        max_length=7,
        default='#7EFC9F',
        validators=[validate_hex_color],
        help_text='Primary accent colour (hex, e.g. #7EFC9F). Used for buttons, active nav and icons.',
    )
    accent_color = models.CharField(
        max_length=7,
        default='#236871',
        validators=[validate_hex_color],
        help_text='Secondary colour (hex, e.g. #236871). Used for teal sections and category elements.',
    )
    dark_surface_color = models.CharField(
        max_length=7,
        default='#081F26',
        validators=[validate_hex_color],
        help_text='Dark surface colour (hex, e.g. #081F26). Used for the hero, nav, footer and dark sections.',
    )
    light_surface_color = models.CharField(
        max_length=7,
        default='#FAFAFA',
        validators=[validate_hex_color],
        help_text='Light surface colour (hex, e.g. #FAFAFA). Used for About, Education, Skills and cards.',
    )

    # SEO & Open Graph
    meta_title = models.CharField(
        max_length=160,
        default='Faith Akiror — Full-Stack Developer, UI/UX & Graphic Designer',
    )
    meta_description = models.TextField(
        max_length=320,
        default=(
            'Portfolio of Faith Akiror, a Uganda-based Full-Stack Developer, '
            'UI/UX Designer, Graphic Designer, and Creative Technologist.'
        ),
    )
    og_image = models.ImageField(
        upload_to='branding/',
        blank=True,
        null=True,
        validators=[validate_image_size],
        help_text='Recommended 1200x630px Open Graph share image.',
    )

    # Footer
    footer_tagline = models.CharField(
        max_length=240,
        default='Building meaningful digital experiences through technology, design, and purpose.',
    )
    footer_note = models.CharField(
        max_length=200,
        blank=True,
        default='Based in Uganda · Available for international & remote collaboration.',
    )
    copyright_text = models.CharField(
        max_length=160,
        default='Faith Akiror. All rights reserved.',
    )

    # Contact Settings
    contact_email = models.EmailField(
        blank=True,
        help_text='Public contact email shown in the Contact section (optional until configured).',
    )
    whatsapp_number = models.CharField(
        max_length=32,
        blank=True,
        validators=[
            RegexValidator(
                regex=r'^\+?[0-9\s\-]{7,20}$',
                message='Enter an international WhatsApp number (e.g. +256700000000).',
            )
        ],
        help_text='Optional international WhatsApp number (e.g. +256...). Leave blank to hide.',
    )
    contact_recipient_email = models.EmailField(
        blank=True,
        help_text='Destination inbox for contact form submissions. Falls back to environment variable if blank.',
    )
    contact_form_enabled = models.BooleanField(default=True)
    contact_success_message = models.CharField(
        max_length=255,
        default='Thank you for reaching out. Your message has been received and I will respond shortly.',
    )

    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Global Site Settings'
        verbose_name_plural = 'Global Site Settings'

    def __str__(self) -> str:
        return f'{self.full_name} — Site Settings'

    @property
    def whatsapp_clean_url(self) -> str:
        digits = ''.join(ch for ch in (self.whatsapp_number or '') if ch.isdigit())
        return f'https://wa.me/{digits}' if digits else ''


    def save(self, *args, **kwargs):
        # Newly uploaded SVGs (logo or favicon) are rewritten through the allowlist sanitiser.
        from django.core.files.base import ContentFile

        for field in (self.logo, self.favicon):
            if field and not field._committed and field.name.lower().endswith('.svg'):
                field.seek(0)
                cleaned = sanitize_svg_bytes(field.read())
                field.file = ContentFile(cleaned)
                field.name = field.name.rsplit('/', 1)[-1]
        super().save(*args, **kwargs)


class NavigationItem(models.Model):
    """Editable top-level navigation links."""

    label = models.CharField(max_length=60)
    href = models.CharField(
        max_length=200,
        help_text='Anchor (e.g. #about) or URL path (e.g. /projects/).',
    )
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)
    open_in_new_tab = models.BooleanField(default=False)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Navigation Item'
        verbose_name_plural = 'Navigation Items'

    def __str__(self) -> str:
        return f'{self.label} ({self.href})'


class PageSection(models.Model):
    """Configurable section headings, descriptions, images, ordering, and visibility."""

    class SectionKey(models.TextChoices):
        HERO = 'hero', 'Hero'
        ABOUT = 'about', 'About Me'
        EXPERIENCE = 'experience', 'Experience & Professional Development'
        DESIGN = 'design', 'UI/UX & Digital Product Design'
        PROJECTS = 'projects', 'Projects Portfolio'
        SKILLS = 'skills', 'Skills & Capabilities'
        EDUCATION = 'education', 'Education & Certifications'
        CONTACT = 'contact', 'Contact & Social Links'

    key = models.CharField(max_length=32, choices=SectionKey.choices, unique=True)
    eyebrow = models.CharField(max_length=80, blank=True)
    heading = models.CharField(max_length=160)
    subheading = models.CharField(max_length=240, blank=True)
    description = models.TextField(blank=True)
    section_image = models.ImageField(
        upload_to='sections/',
        blank=True,
        null=True,
        validators=[validate_image_size],
    )
    primary_cta_label = models.CharField(max_length=80, blank=True)
    primary_cta_url = models.CharField(max_length=200, blank=True)
    secondary_cta_label = models.CharField(max_length=80, blank=True)
    secondary_cta_url = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Page Section'
        verbose_name_plural = 'Page Sections (Order & Headings)'

    def __str__(self) -> str:
        return f'{self.get_key_display()} — {self.heading}'


class HeroSection(models.Model):
    """Editable Hero section configuration, portrait, and title animation settings."""

    class AnimationType(models.TextChoices):
        TYPEWRITER = 'typewriter', 'Typewriter with Cursor'
        FADE = 'fade', 'Smooth Fade Transition'
        SLIDE = 'slide', 'Vertical Slide Transition'

    greeting = models.CharField(max_length=140, default='Hello, I’m Faith Akiror.')
    headline = models.CharField(
        max_length=200,
        blank=True,
        help_text='Optional static prefix or subtitle above the animated role titles.',
    )
    introduction = models.TextField(
        default=(
            'I build functional, beautiful, and meaningful digital experiences '
            'by combining software development, user-centered design, and creativity.'
        )
    )
    portrait = models.ImageField(
        upload_to='hero/',
        blank=True,
        null=True,
        validators=[validate_image_size],
        help_text='Upload Faith Akiror’s professional portrait photo.',
    )
    portrait_alt = models.CharField(max_length=160, default='Portrait of Faith Akiror')
    background_image = models.ImageField(
        upload_to='hero/',
        blank=True,
        null=True,
        validators=[validate_image_size],
        help_text='Optional subtle background texture or studio backdrop.',
    )

    animation_type = models.CharField(
        max_length=20,
        choices=AnimationType.choices,
        default=AnimationType.TYPEWRITER,
    )
    animation_speed_ms = models.PositiveIntegerField(
        default=70,
        help_text='Typing/transition speed in milliseconds.',
    )
    animation_pause_ms = models.PositiveIntegerField(
        default=1800,
        help_text='Pause duration on each completed title in milliseconds.',
    )
    enable_background_animation = models.BooleanField(default=True)

    primary_button_text = models.CharField(max_length=60, default='View My Projects')
    primary_button_link = models.CharField(max_length=200, default='#projects')
    show_primary_button = models.BooleanField(default=True)

    secondary_button_text = models.CharField(max_length=60, default='Download My CV')
    show_secondary_button = models.BooleanField(default=True)

    show_social_links = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Hero Section'
        verbose_name_plural = 'Hero Section'

    def __str__(self) -> str:
        return self.greeting


class AnimatedTitle(models.Model):
    """Cycling role headlines displayed in the Hero section."""

    title = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Hero Animated Title'
        verbose_name_plural = 'Hero Animated Titles'

    def __str__(self) -> str:
        return self.title


class CVDocument(models.Model):
    """Uploaded CV PDF managed via Admin and served through a dedicated download endpoint."""

    title = models.CharField(max_length=120, default='Faith Akiror CV')
    cv_file = models.FileField(
        upload_to='cv/',
        blank=True,
        null=True,
        validators=[validate_pdf_file],
        help_text='Upload a valid PDF file. Replace at any time.',
    )
    download_filename = models.CharField(
        max_length=120,
        default='Faith_Akiror_CV.pdf',
        help_text='Filename presented to visitors when downloading (must end in .pdf).',
    )
    button_label = models.CharField(max_length=60, default='Download My CV')
    unavailable_message = models.CharField(
        max_length=255,
        default='My CV PDF is currently being updated. Please check back shortly or get in touch via the contact form.',
    )
    is_visible = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-id']
        verbose_name = 'CV Document'
        verbose_name_plural = 'CV Management'

    def __str__(self) -> str:
        status = 'Uploaded' if self.is_available else 'No PDF Uploaded'
        return f'{self.title} ({status})'

    def clean(self):
        super().clean()
        if self.download_filename and not self.download_filename.lower().endswith('.pdf'):
            self.download_filename = f'{self.download_filename}.pdf'

    @property
    def is_available(self) -> bool:
        if not (self.is_active and self.is_visible and self.cv_file):
            return False
        try:
            return self.cv_file.storage.exists(self.cv_file.name) and self.cv_file.size > 0
        except Exception:
            return False

    @property
    def safe_download_filename(self) -> str:
        base = os.path.basename(self.download_filename or 'Faith_Akiror_CV.pdf')
        if not base.lower().endswith('.pdf'):
            base += '.pdf'
        return base


class AboutSection(models.Model):
    """Editable About Me section content and portrait."""

    heading = models.CharField(max_length=160, default='From Understanding People to Building Digital Products')
    lead_statement = models.TextField(
        default=(
            'My background in Human Resource Management taught me how people think, '
            'communicate, collaborate, and navigate complex systems—principles that now guide '
            'every line of code I write and every interface I design.'
        )
    )
    biography = models.TextField(
        help_text='Core biography paragraphs (separate paragraphs with a blank line).'
    )
    hr_transition_story = models.TextField(
        blank=True,
        help_text='Your transition from Human Resource Management into technology and product design.',
    )
    brand_statement = models.CharField(
        max_length=280,
        default='Building meaningful digital experiences through technology, design, and purpose.',
    )
    portrait = models.ImageField(
        upload_to='about/',
        blank=True,
        null=True,
        validators=[validate_image_size],
        help_text='Optional secondary portrait or studio photo for the About section.',
    )
    portrait_alt = models.CharField(max_length=160, default='Faith Akiror working on digital products')
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'About Section'
        verbose_name_plural = 'About Section'

    def __str__(self) -> str:
        return self.heading

    @property
    def biography_paragraphs(self) -> list[str]:
        return [p.strip() for p in (self.biography or '').split('\n\n') if p.strip()]


class AboutHighlight(models.Model):
    """Key multidisciplinary capabilities highlighted in the About section."""

    title = models.CharField(max_length=100)
    description = models.CharField(max_length=240, blank=True)
    icon_name = models.CharField(
        max_length=40,
        default='sparkles',
        help_text='Lucide icon name (e.g. code-2, smartphone, layout, palette, users).',
    )
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'About Capability Highlight'
        verbose_name_plural = 'About Capability Highlights'

    def __str__(self) -> str:
        return self.title


class Experience(models.Model):
    """Work experience and professional development entries."""

    class Track(models.TextChoices):
        WORK = 'work', 'Work Experience'
        DEVELOPMENT = 'development', 'Professional Development & Programs'

    class EmploymentType(models.TextChoices):
        FULL_TIME = 'full_time', 'Full-Time'
        FREELANCE = 'freelance', 'Freelance / Studio'
        CONTRACT = 'contract', 'Contract'
        APPRENTICESHIP = 'apprenticeship', 'Apprenticeship'
        TRAINING = 'training', 'Training Program'

    job_title = models.CharField(max_length=140)
    company = models.CharField(max_length=140)
    track = models.CharField(max_length=20, choices=Track.choices, default=Track.WORK)
    employment_type = models.CharField(
        max_length=24,
        choices=EmploymentType.choices,
        default=EmploymentType.FULL_TIME,
    )
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    display_date = models.CharField(
        max_length=80,
        blank=True,
        help_text='Optional exact display label (e.g. "2023" or "Ongoing"). Prevents guessing unconfirmed dates.',
    )
    is_current = models.BooleanField(default=False)
    location = models.CharField(max_length=120, blank=True, default='Uganda')
    summary = models.TextField(blank=True)
    responsibilities = models.TextField(
        blank=True,
        help_text='Enter one responsibility per line.',
    )
    achievements = models.TextField(
        blank=True,
        help_text='Optional achievements, one per line.',
    )
    technologies = models.CharField(
        max_length=280,
        blank=True,
        help_text='Comma-separated tools/technologies (e.g. Python, Django, Figma).',
    )
    company_logo = models.ImageField(
        upload_to='experience/',
        blank=True,
        null=True,
        validators=[validate_image_size],
    )
    order = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=16,
        choices=PublishStatus.choices,
        default=PublishStatus.PUBLISHED,
    )
    is_visible = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Experience Entry'
        verbose_name_plural = 'Experience & Professional Development'

    def __str__(self) -> str:
        return f'{self.job_title} — {self.company}'

    @property
    def responsibilities_list(self) -> list[str]:
        return _split_lines(self.responsibilities)

    @property
    def achievements_list(self) -> list[str]:
        return _split_lines(self.achievements)

    @property
    def technologies_list(self) -> list[str]:
        return _split_csv(self.technologies)

    @property
    def date_range_display(self) -> str:
        if self.display_date:
            return self.display_date
        if self.start_date and self.end_date:
            return f'{self.start_date.strftime("%b %Y")} – {self.end_date.strftime("%b %Y")}'
        if self.start_date and self.is_current:
            return f'{self.start_date.strftime("%b %Y")} – Present'
        if self.start_date:
            return self.start_date.strftime('%Y')
        return ''


class ProjectCategory(models.Model):
    """Portfolio and design project categories."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    description = models.CharField(max_length=240, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Project Category'
        verbose_name_plural = 'Project Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Project(models.Model):
    """Full-stack engineering, UI/UX design, and branding projects."""

    class ProjectStatus(models.TextChoices):
        LIVE = 'live', 'Live / Deployed'
        COMPLETED = 'completed', 'Completed'
        IN_PROGRESS = 'in_progress', 'In Development'
        CONCEPT = 'concept', 'Design Concept / Case Study'

    class DeviceFrame(models.TextChoices):
        NONE = 'none', 'Editorial Card (No Device Frame)'
        MOBILE = 'mobile', 'Mobile App Frame (iOS / Android)'
        DESKTOP = 'desktop', 'Desktop / Web Browser Frame'
        BOTH = 'both', 'Mobile + Desktop Preview'

    name = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    short_description = models.CharField(max_length=260)
    detailed_description = models.TextField()
    primary_category = models.ForeignKey(
        ProjectCategory,
        on_delete=models.PROTECT,
        related_name='primary_projects',
    )
    categories = models.ManyToManyField(
        ProjectCategory,
        blank=True,
        related_name='projects',
        help_text='Additional categories where this project should appear when filtering.',
    )
    technologies = models.CharField(
        max_length=300,
        blank=True,
        help_text='Comma-separated technologies and design tools (e.g. Python, Django, Figma).',
    )
    project_status = models.CharField(
        max_length=20,
        choices=ProjectStatus.choices,
        default=ProjectStatus.IN_PROGRESS,
    )
    cover_image = models.ImageField(
        upload_to='projects/covers/',
        blank=True,
        null=True,
        validators=[validate_image_size],
    )
    cover_alt = models.CharField(max_length=160, blank=True)

    # Real external links (optional — never fabricate)
    github_url = models.URLField(blank=True, help_text='Optional real GitHub repository URL.')
    live_demo_url = models.URLField(blank=True, help_text='Optional real deployed live URL.')
    figma_url = models.URLField(blank=True, help_text='Optional real Figma prototype URL.')

    # UI/UX & Digital Product Design Showcase fields
    is_design_showcase = models.BooleanField(
        default=False,
        help_text='Display this project in the dedicated UI/UX & Digital Product Design section.',
    )
    device_frame = models.CharField(
        max_length=16,
        choices=DeviceFrame.choices,
        default=DeviceFrame.DESKTOP,
    )
    problem_statement = models.TextField(blank=True)
    design_process = models.TextField(blank=True)
    design_solution = models.TextField(blank=True)
    case_study = models.TextField(
        blank=True,
        help_text='Extended architecture or UX case study narrative.',
    )

    is_featured = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=16,
        choices=PublishStatus.choices,
        default=PublishStatus.PUBLISHED,
    )
    is_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order', '-is_featured', '-updated_at']
        verbose_name = 'Project'
        verbose_name_plural = 'Projects & Design Case Studies'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse('portfolio:project_detail', kwargs={'slug': self.slug})

    @property
    def technologies_list(self) -> list[str]:
        return _split_csv(self.technologies)

    @property
    def all_category_slugs(self) -> list[str]:
        slugs = {self.primary_category.slug}
        slugs.update(self.categories.values_list('slug', flat=True))
        return sorted(slugs)

    @property
    def all_category_names(self) -> list[str]:
        names = [self.primary_category.name]
        for cat in self.categories.all():
            if cat.name not in names:
                names.append(cat.name)
        return names


class ProjectMedia(models.Model):
    """Screenshots, mobile mockups, user flows, and design system plates for a project."""

    class MediaType(models.TextChoices):
        SCREENSHOT = 'screenshot', 'Website / App Screenshot'
        MOBILE_MOCKUP = 'mobile_mockup', 'Mobile App Mockup (iOS / Android)'
        DESKTOP_MOCKUP = 'desktop_mockup', 'Desktop / Dashboard Mockup'
        USER_FLOW = 'user_flow', 'User Flow / Architecture'
        DESIGN_SYSTEM = 'design_system', 'Design System / Brand Kit'
        WIREFRAME = 'wireframe', 'Wireframe / Prototype'

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='media_items')
    title = models.CharField(max_length=120)
    caption = models.CharField(max_length=240, blank=True)
    media_type = models.CharField(
        max_length=20,
        choices=MediaType.choices,
        default=MediaType.SCREENSHOT,
    )
    image = models.ImageField(
        upload_to='projects/gallery/',
        validators=[validate_image_size],
    )
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Project Screenshot / Mockup'
        verbose_name_plural = 'Project Screenshots & Mockups'

    def __str__(self) -> str:
        return f'{self.project.name} — {self.title}'


class SkillCategory(models.Model):
    """Logical groupings for technical and creative skills."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    description = models.CharField(max_length=200, blank=True)
    icon_name = models.CharField(max_length=40, default='layers')
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Skill Category'
        verbose_name_plural = 'Skill Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Skill(models.Model):
    """Individual skills displayed without arbitrary percentage ratings."""

    category = models.ForeignKey(SkillCategory, on_delete=models.CASCADE, related_name='skills')
    name = models.CharField(max_length=80)
    icon_name = models.CharField(max_length=40, blank=True, default='check-circle-2')
    description = models.CharField(max_length=180, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['category__order', 'order', 'id']
        verbose_name = 'Skill'
        verbose_name_plural = 'Skills'

    def __str__(self) -> str:
        return f'{self.name} ({self.category.name})'


class EducationCertification(models.Model):
    """Academic degrees, professional training, and verified certifications."""

    class EntryType(models.TextChoices):
        DEGREE = 'degree', 'Academic Degree'
        TRAINING = 'training', 'Professional Training / Apprenticeship'
        CERTIFICATION = 'certification', 'Certification'

    class CompletionStatus(models.TextChoices):
        COMPLETED = 'completed', 'Completed'
        ONGOING = 'ongoing', 'Ongoing / In Training'

    entry_type = models.CharField(max_length=20, choices=EntryType.choices, default=EntryType.DEGREE)
    institution = models.CharField(max_length=160)
    qualification = models.CharField(max_length=180)
    course = models.CharField(max_length=180, blank=True)
    date_label = models.CharField(
        max_length=80,
        blank=True,
        help_text='e.g. "Graduated: 2019" or leave blank if unconfirmed.',
    )
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    description = models.TextField(blank=True)
    certificate_file = models.FileField(
        upload_to='certificates/',
        blank=True,
        null=True,
        validators=[validate_pdf_file],
        help_text='Optional PDF certificate.',
    )
    completion_status = models.CharField(
        max_length=20,
        choices=CompletionStatus.choices,
        default=CompletionStatus.COMPLETED,
    )
    order = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=16,
        choices=PublishStatus.choices,
        default=PublishStatus.PUBLISHED,
    )
    is_visible = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Education / Training'
        verbose_name_plural = 'Education & Certifications'

    def __str__(self) -> str:
        return f'{self.qualification} — {self.institution}'


class SocialLink(models.Model):
    """Editable social media and professional profile links."""

    class Platform(models.TextChoices):
        LINKEDIN = 'linkedin', 'LinkedIn'
        GITHUB = 'github', 'GitHub'
        X = 'x', 'X (Twitter)'
        EMAIL = 'email', 'Email'
        WHATSAPP = 'whatsapp', 'WhatsApp'
        DRIBBBLE = 'dribbble', 'Dribbble'
        BEHANCE = 'behance', 'Behance'
        WEBSITE = 'website', 'Website'
        OTHER = 'other', 'Other'

    platform = models.CharField(max_length=24, choices=Platform.choices, default=Platform.OTHER)
    label = models.CharField(max_length=80)
    url = models.CharField(
        max_length=300,
        blank=True,
        help_text='Enter a full https:// URL or mailto: address. Leave blank or uncheck Visible until ready.',
    )
    icon_name = models.CharField(
        max_length=40,
        default='external-link',
        help_text='Lucide icon name (e.g. linkedin, github, twitter, mail, message-circle).',
    )
    order = models.PositiveIntegerField(default=0)
    is_visible = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Social Link'
        verbose_name_plural = 'Social Links'

    def __str__(self) -> str:
        return f'{self.label} ({self.get_platform_display()})'

    @property
    def is_ready(self) -> bool:
        return bool(self.is_visible and self.url and self.url.strip())


class ContactMessage(models.Model):
    """Persisted contact form submissions for auditability and admin review."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=180)
    message = models.TextField()
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.CharField(max_length=300, blank=True)
    is_read = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)
    email_error = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact Inquiry'
        verbose_name_plural = 'Contact Inquiries'

    def __str__(self) -> str:
        return f'{self.subject} — {self.name} ({self.created_at:%Y-%m-%d})'
