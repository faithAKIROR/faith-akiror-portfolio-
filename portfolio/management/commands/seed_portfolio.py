from django.core.management.base import BaseCommand
from django.db import transaction

from portfolio.models import (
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
    PublishStatus,
    SiteSettings,
    Skill,
    SkillCategory,
    SocialLink,
)


class Command(BaseCommand):
    help = 'Seed Faith Akiror portfolio CMS with initial authentic database records.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Update existing seeded records back to default initial values.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        reset = options.get('reset', False)

        # 1. Global Site Settings
        if reset or not SiteSettings.objects.exists():
            SiteSettings.objects.update_or_create(
                id=1,
                defaults={
                    'full_name': 'Faith Akiror',
                    'professional_title': 'Full-Stack Developer | UI/UX Designer | Graphic Designer',
                    'location': 'Uganda',
                    'brand_statement': 'Building meaningful digital experiences through technology, design, and purpose.',
                    'monogram': 'FA',
                    'primary_color': '#7EFC9F',
                    'accent_color': '#236871',
                    'dark_surface_color': '#081F26',
                    'light_surface_color': '#FAFAFA',
                    'meta_title': 'Faith Akiror — Full-Stack Developer, UI/UX & Graphic Designer',
                    'meta_description': (
                        'Portfolio of Faith Akiror, a Uganda-based Full-Stack Developer, '
                        'UI/UX Designer, Graphic Designer, and Creative Technologist.'
                    ),
                    'footer_tagline': 'Building meaningful digital experiences through technology, design, and purpose.',
                    'footer_note': 'Based in Uganda · Available for international & remote opportunities.',
                    'copyright_text': 'Faith Akiror. All rights reserved.',
                    'contact_form_enabled': True,
                    'is_active': True,
                },
            )

        # 2. Navigation Items
        nav_defaults = [
            ('Home', '#home', 1),
            ('About', '#about', 2),
            ('Experience', '#experience', 3),
            ('Design', '#design', 4),
            ('Projects', '#projects', 5),
            ('Skills', '#skills', 6),
            ('Contact', '#contact', 7),
        ]
        if reset or not NavigationItem.objects.exists():
            for label, href, order in nav_defaults:
                NavigationItem.objects.update_or_create(
                    href=href,
                    defaults={'label': label, 'order': order, 'is_visible': True},
                )

        # 3. Page Sections (Order, Headings, Visibility)
        sections_data = [
            (
                PageSection.SectionKey.HERO,
                '',
                'Hello, I’m Faith Akiror.',
                '',
                '',
                1,
            ),
            (
                PageSection.SectionKey.ABOUT,
                '01 · About Me',
                'People-First Thinking Meets Full-Stack Craft',
                '',
                'Combining Human Resource Management, software engineering, and visual design to build solutions that genuinely serve people.',
                2,
            ),
            (
                PageSection.SectionKey.EXPERIENCE,
                '02 · Journey',
                'Experience & Professional Development',
                '',
                'Roles across human resource leadership, freelance digital product studios, and structured engineering training.',
                3,
            ),
            (
                PageSection.SectionKey.DESIGN,
                '03 · Digital Product Design',
                'UI/UX & Digital Product Design',
                '',
                'User-centered mobile applications, web platforms, dashboards, design systems, and brand identities shaped from problem to prototype.',
                4,
            ),
            (
                PageSection.SectionKey.PROJECTS,
                '04 · Portfolio',
                'Selected Projects',
                '',
                'Real-world software engineering, social impact platforms, and creative brand work.',
                5,
            ),
            (
                PageSection.SectionKey.SKILLS,
                '05 · Capabilities',
                'Skills & Technical Stack',
                '',
                'An integrated toolkit spanning frontend interfaces, Python & Django backends, product design, and developer tooling.',
                6,
            ),
            (
                PageSection.SectionKey.EDUCATION,
                '06 · Foundation',
                'Education & Training',
                '',
                'Academic grounding in Human Resource Management alongside continuous technical and cybersecurity training.',
                7,
            ),
            (
                PageSection.SectionKey.CONTACT,
                '07 · Connect',
                'Let’s Build Something Meaningful',
                '',
                'Open to software development roles, UI/UX design collaborations, and purpose-driven digital product projects.',
                8,
            ),
        ]
        for key, eyebrow, heading, subheading, desc, order in sections_data:
            defaults = {
                'eyebrow': eyebrow,
                'heading': heading,
                'subheading': subheading,
                'description': desc,
                'order': order,
                'is_visible': True,
            }
            if reset:
                PageSection.objects.update_or_create(key=key, defaults=defaults)
            else:
                PageSection.objects.get_or_create(key=key, defaults=defaults)

        # 4. Hero Section & Animated Titles
        if reset or not HeroSection.objects.exists():
            HeroSection.objects.update_or_create(
                id=1,
                defaults={
                    'greeting': 'Hello, I’m Faith Akiror.',
                    'headline': '',
                    'introduction': (
                        'I build functional, beautiful, and meaningful digital experiences '
                        'by combining software development, user-centered design, and creativity.'
                    ),
                    'portrait_alt': 'Portrait of Faith Akiror',
                    'animation_type': HeroSection.AnimationType.TYPEWRITER,
                    'animation_speed_ms': 70,
                    'animation_pause_ms': 1800,
                    'enable_background_animation': True,
                    'primary_button_text': 'View My Projects',
                    'primary_button_link': '#projects',
                    'show_primary_button': True,
                    'secondary_button_text': 'Download My CV',
                    'show_secondary_button': True,
                    'show_social_links': True,
                    'is_active': True,
                },
            )

        titles = [
            ('Full-Stack Developer', 1),
            ('UI/UX Designer', 2),
            ('Graphic Designer', 3),
            ('Creative Technologist', 4),
        ]
        if reset or not AnimatedTitle.objects.exists():
            for title, order in titles:
                AnimatedTitle.objects.update_or_create(
                    title=title,
                    defaults={'order': order, 'is_visible': True},
                )

        # 5. CV Document (no fake file generated — ready for real PDF upload in Admin)
        if not CVDocument.objects.exists():
            CVDocument.objects.create(
                title='Faith Akiror CV',
                download_filename='Faith_Akiror_CV.pdf',
                button_label='Download My CV',
                unavailable_message=(
                    'My CV PDF has not been uploaded yet or is currently being updated. '
                    'Please reach out via the contact form to request a copy.'
                ),
                is_visible=True,
                is_active=True,
            )

        # 6. About Section & Highlights
        if reset or not AboutSection.objects.exists():
            AboutSection.objects.update_or_create(
                id=1,
                defaults={
                    'heading': 'Bridging Human Understanding, Engineering & Visual Craft',
                    'lead_statement': (
                        'My background in Human Resource Management shaped how I listen to people, '
                        'clarify messy problems, and build teams—skills that sit at the heart of great software and design.'
                    ),
                    'biography': (
                        'I am a Uganda-based Full-Stack Developer, UI/UX Designer, and Graphic Designer '
                        'passionate about crafting digital products that solve tangible challenges and respect the people who use them.\n\n'
                        'Whether architecting a Python and Django backend, mapping intuitive mobile user flows, '
                        'or building a cohesive visual identity, I bring structure, empathy, and precision to every stage of delivery.'
                    ),
                    'hr_transition_story': (
                        'Starting my career in Human Resource Management at Makerere University Business School '
                        'and in HR leadership taught me to diagnose human workflows, communicate clearly across stakeholders, '
                        'and design systems people can actually adopt. Transitioning into software development and digital product design '
                        'allowed me to turn that human-centered lens into real applications and interfaces.'
                    ),
                    'brand_statement': 'Building meaningful digital experiences through technology, design, and purpose.',
                    'portrait_alt': 'Faith Akiror',
                    'is_active': True,
                },
            )

        highlights = [
            ('Software Development', 'Full-stack web applications powered by Python, Django, REST APIs, and tested logic.', 'code-2', 1),
            ('UI/UX & Mobile App Design', 'User-centered Android, iOS, and responsive web interfaces grounded in clear flows.', 'smartphone', 2),
            ('Web Application & Dashboard Design', 'Structured information architecture, admin panels, and intuitive digital products.', 'layout-dashboard', 3),
            ('Graphic Design & Branding', 'Cohesive visual identities, typography systems, and purposeful brand storytelling.', 'palette', 4),
            ('Human-Centered Thinking', 'Problem framing shaped by Human Resource Management, empathy, and real-world clarity.', 'users', 5),
        ]
        if reset or not AboutHighlight.objects.exists():
            for title, desc, icon, order in highlights:
                AboutHighlight.objects.update_or_create(
                    title=title,
                    defaults={'description': desc, 'icon_name': icon, 'order': order, 'is_visible': True},
                )

        # 7. Experience & Professional Development (No invented dates!)
        experiences = [
            {
                'job_title': 'HR Manager',
                'company': 'Asakawalo Enterprises',
                'track': Experience.Track.WORK,
                'employment_type': Experience.EmploymentType.FULL_TIME,
                'display_date': '2023',
                'location': 'Uganda',
                'summary': 'Led people operations, organizational administration, and structured hiring workflows.',
                'responsibilities': (
                    'Talent management\n'
                    'Recruitment and selection\n'
                    'Employee engagement\n'
                    'HR policies and administration'
                ),
                'technologies': 'People Operations, Recruitment, HR Administration',
                'order': 1,
            },
            {
                'job_title': 'Freelance Software Developer & Designer',
                'company': 'Faith Creative Studio',
                'track': Experience.Track.WORK,
                'employment_type': Experience.EmploymentType.FREELANCE,
                'display_date': '',
                'location': 'Uganda',
                'summary': 'Partnering with founders, initiatives, and organizations to design and build web software, mobile interfaces, and visual identities.',
                'responsibilities': (
                    'Developing web applications\n'
                    'Building software solutions\n'
                    'Designing mobile application interfaces\n'
                    'Designing responsive websites\n'
                    'Creating UI/UX prototypes\n'
                    'Graphic design and branding\n'
                    'Working with clients to transform ideas into digital products'
                ),
                'technologies': 'Python, Django, HTML, CSS, JavaScript, Figma',
                'order': 2,
            },
            {
                'job_title': 'Ethical Hacker Training',
                'company': 'Cisco Networking Academy',
                'track': Experience.Track.DEVELOPMENT,
                'employment_type': Experience.EmploymentType.TRAINING,
                'display_date': '',
                'summary': 'Security fundamentals, threat awareness, and ethical security testing practices.',
                'order': 3,
            },
            {
                'job_title': 'Software & Product Development Program',
                'company': 'Agility Africa',
                'track': Experience.Track.DEVELOPMENT,
                'employment_type': Experience.EmploymentType.TRAINING,
                'display_date': '',
                'summary': 'Collaborative software engineering practices, agile problem-solving, and digital delivery.',
                'order': 4,
            },
            {
                'job_title': 'CodeQueen Cohort 14',
                'company': 'CodeQueen',
                'track': Experience.Track.DEVELOPMENT,
                'employment_type': Experience.EmploymentType.TRAINING,
                'display_date': '',
                'summary': 'Intensive software development cohort strengthening full-stack web engineering skills.',
                'order': 5,
            },
            {
                'job_title': 'SheCodes Plus & AI Training',
                'company': 'SheCodes',
                'track': Experience.Track.DEVELOPMENT,
                'employment_type': Experience.EmploymentType.TRAINING,
                'display_date': '',
                'summary': 'Frontend web application engineering, JavaScript interactivity, and applied AI workflows.',
                'order': 6,
            },
            {
                'job_title': 'Apprenticeship Program',
                'company': 'Refactory Uganda',
                'track': Experience.Track.DEVELOPMENT,
                'employment_type': Experience.EmploymentType.APPRENTICESHIP,
                'display_date': '',
                'summary': 'Industry-focused software engineering apprenticeship centered on production-grade development practices.',
                'order': 7,
            },
        ]
        if reset or not Experience.objects.exists():
            for exp in experiences:
                Experience.objects.update_or_create(
                    job_title=exp['job_title'],
                    company=exp['company'],
                    defaults={**exp, 'status': PublishStatus.PUBLISHED, 'is_visible': True},
                )

        # 8. Project Categories (all 8 required categories)
        category_names = [
            ('Mobile App Design', 'mobile-app-design', 1),
            ('Web App Design', 'web-app-design', 2),
            ('Website Design', 'website-design', 3),
            ('UI/UX Case Study', 'ui-ux-case-study', 4),
            ('Dashboard Design', 'dashboard-design', 5),
            ('Graphic Design', 'graphic-design', 6),
            ('Branding and Visual Identity', 'branding-and-visual-identity', 7),
            ('Full-Stack Development', 'full-stack-development', 8),
        ]
        cats = {}
        for name, slug, order in category_names:
            defaults = {'name': name, 'order': order, 'is_visible': True}
            if reset:
                obj, _ = ProjectCategory.objects.update_or_create(slug=slug, defaults=defaults)
            else:
                # Keep admin edits (renamed, reordered, hidden categories) across deploys.
                obj, _ = ProjectCategory.objects.get_or_create(slug=slug, defaults=defaults)
            cats[slug] = obj

        # 9. Real Projects (NO invented URLs or false deployment claims)
        projects_data = [
            {
                'name': 'League OS',
                'slug': 'league-os',
                'short_description': 'A sports prediction and trading platform focused on Ugandan sports.',
                'detailed_description': (
                    'League OS is a digital sports prediction and trading product built around Ugandan sports leagues and fans. '
                    'Designed with a mobile-first interface and structured web architecture to make match insights, predictions, '
                    'and community participation intuitive and engaging.'
                ),
                'primary_category': cats['web-app-design'],
                'extra_cats': ['mobile-app-design', 'ui-ux-case-study', 'full-stack-development'],
                'technologies': 'Python, Django, Figma, Mobile UI/UX, JavaScript',
                'project_status': Project.ProjectStatus.IN_PROGRESS,
                'is_design_showcase': True,
                'device_frame': Project.DeviceFrame.MOBILE,
                'problem_statement': 'Ugandan sports fans lack a dedicated, intuitive mobile-first platform tailored to local leagues for structured predictions and match engagement.',
                'design_process': 'Mapped core fan user flows, designed mobile Android/iOS interface screens, and established clear visual hierarchy for match cards and prediction states.',
                'design_solution': 'A focused mobile and web app experience combining clean real-time readability with accessible prediction workflows.',
                'is_featured': True,
                'display_order': 1,
            },
            {
                'name': 'MANYA',
                'slug': 'manya',
                'short_description': 'A digital platform focused on Ugandan laws, policies, and accessible legal information, including multilingual support.',
                'detailed_description': (
                    'MANYA lowers barriers to civic and legal literacy by organizing Ugandan laws and public policies into clear, '
                    'searchable, human-readable digital resources with multilingual accessibility.'
                ),
                'primary_category': cats['full-stack-development'],
                'extra_cats': ['web-app-design', 'ui-ux-case-study'],
                'technologies': 'Python, Django, PostgreSQL, Information Architecture, UI/UX Design',
                'project_status': Project.ProjectStatus.IN_PROGRESS,
                'is_design_showcase': True,
                'device_frame': Project.DeviceFrame.DESKTOP,
                'problem_statement': 'Legal statutes and public policies are often dense, fragmented, and difficult for everyday citizens to navigate in their preferred language.',
                'design_process': 'Structured legal topics into intuitive categories, crafted low-friction search and reading layouts, and planned multilingual content flows.',
                'design_solution': 'An accessible web platform prioritizing readable typography, clear policy summaries, and language inclusivity.',
                'is_featured': True,
                'display_order': 2,
            },
            {
                'name': 'ROOTS Foundation Uganda',
                'slug': 'roots-foundation-uganda',
                'short_description': 'A social impact initiative focused on education, empowerment, and breaking cycles of single motherhood.',
                'detailed_description': (
                    'ROOTS Foundation Uganda is a purpose-driven social impact initiative dedicated to education, skills empowerment, '
                    'and sustainable community support for young women and mothers.'
                ),
                'primary_category': cats['website-design'],
                'extra_cats': ['branding-and-visual-identity', 'ui-ux-case-study'],
                'technologies': 'UI/UX Design, Responsive Web Design, Brand Storytelling, HTML, CSS',
                'project_status': Project.ProjectStatus.COMPLETED,
                'is_design_showcase': True,
                'device_frame': Project.DeviceFrame.DESKTOP,
                'problem_statement': 'Social impact organizations need dignified, clear digital storytelling that communicates mission, builds trust with partners, and centers community voices.',
                'design_process': 'Developed empathetic visual storytelling, clear program hierarchy, and a warm, grounded visual identity.',
                'design_solution': 'A responsive website and brand direction that highlights impact programs with clarity and warmth.',
                'is_featured': True,
                'display_order': 3,
            },
            {
                'name': 'Faith Creative Studio',
                'slug': 'faith-creative-studio',
                'short_description': 'My creative brand for software development, graphic design, branding, and digital experiences.',
                'detailed_description': (
                    'Faith Creative Studio brings together full-stack software engineering, UI/UX product design, '
                    'and graphic branding to help businesses and initiatives move from early concepts to cohesive digital products.'
                ),
                'primary_category': cats['branding-and-visual-identity'],
                'extra_cats': ['graphic-design', 'website-design'],
                'technologies': 'Branding, Graphic Design, Figma, HTML, CSS, JavaScript',
                'project_status': Project.ProjectStatus.LIVE,
                'is_design_showcase': True,
                'device_frame': Project.DeviceFrame.DESKTOP,
                'problem_statement': 'Early-stage teams often struggle with fragmented engineering and visual branding handled by disconnected vendors.',
                'design_process': 'Unified brand strategy, visual communication systems, and web implementation under a single studio identity.',
                'design_solution': 'A cohesive studio practice delivering end-to-end digital branding, prototypes, and web applications.',
                'is_featured': False,
                'display_order': 4,
            },
            {
                'name': 'Python Calculator App',
                'slug': 'python-calculator-app',
                'short_description': 'A Python project demonstrating programming fundamentals, testing, and development practices.',
                'detailed_description': (
                    'A clean Python engineering project focused on modular code organization, input validation, '
                    'automated unit testing with pytest, and disciplined software development workflows.'
                ),
                'primary_category': cats['full-stack-development'],
                'extra_cats': [],
                'technologies': 'Python, pytest, Git, Clean Architecture',
                'project_status': Project.ProjectStatus.COMPLETED,
                'is_design_showcase': False,
                'device_frame': Project.DeviceFrame.NONE,
                'is_featured': False,
                'display_order': 5,
            },
        ]

        if reset or not Project.objects.exists():
            for pdata in projects_data:
                extra_slugs = pdata.pop('extra_cats')
                project, _ = Project.objects.update_or_create(
                    slug=pdata['slug'],
                    defaults={**pdata, 'status': PublishStatus.PUBLISHED, 'is_visible': True},
                )
                project.categories.set([cats[s] for s in extra_slugs])

        # 10. Skills (No fake percentage ratings!)
        skills_data = [
            (
                'Frontend',
                'frontend',
                'monitor-smartphone',
                'Semantic, responsive, and accessible web interfaces.',
                1,
                [
                    ('HTML', 'Semantic HTML5 & accessibility', 'file-code-2'),
                    ('CSS', 'Modern layouts, Grid, Flexbox & design tokens', 'paintbrush'),
                    ('JavaScript', 'Interactive DOM & progressive enhancement', 'braces'),
                    ('Responsive Web Development', 'Mobile, tablet & desktop craftsmanship', 'smartphone'),
                ],
            ),
            (
                'Backend',
                'backend',
                'server',
                'Maintainable Python applications, APIs, and CMS architectures.',
                2,
                [
                    ('Python', 'Core language, clean logic & automation', 'terminal'),
                    ('Django', 'MVC/MVT architecture, ORM, Auth & Admin CMS', 'layers'),
                    ('Django REST Framework', 'Serializers, API views & validation', 'webhook'),
                ],
            ),
            (
                'Design',
                'design',
                'pen-tool',
                'Digital product design, mobile interfaces, and visual communication.',
                3,
                [
                    ('UI/UX Design', 'User flows, wireframing & prototyping', 'compass'),
                    ('Mobile App Design', 'Android & iOS interface design', 'smartphone'),
                    ('Figma', 'Component systems & interactive prototypes', 'figma'),
                    ('Graphic Design', 'Editorial layouts & visual assets', 'image'),
                    ('Branding', 'Identity systems & visual storytelling', 'sparkles'),
                    ('Visual Communication', 'Typography, hierarchy & clarity', 'eye'),
                ],
            ),
            (
                'Tools',
                'tools',
                'wrench',
                'Version control, databases, containers, and testing.',
                4,
                [
                    ('Git', 'Branching & collaborative workflows', 'git-branch'),
                    ('GitHub', 'Repositories, code review & tracking', 'github'),
                    ('VS Code', 'Primary development environment', 'code'),
                    ('Docker', 'Reproducible environments & containers', 'box'),
                    ('PostgreSQL', 'Production relational database', 'database'),
                    ('pytest', 'Automated unit & integration testing', 'check-circle-2'),
                ],
            ),
        ]

        if reset or not SkillCategory.objects.exists():
            for cat_name, cat_slug, cat_icon, cat_desc, cat_order, skill_items in skills_data:
                cat_obj, _ = SkillCategory.objects.update_or_create(
                    slug=cat_slug,
                    defaults={
                        'name': cat_name,
                        'icon_name': cat_icon,
                        'description': cat_desc,
                        'order': cat_order,
                        'is_visible': True,
                    },
                )
                for idx, (s_name, s_desc, s_icon) in enumerate(skill_items, start=1):
                    Skill.objects.update_or_create(
                        category=cat_obj,
                        name=s_name,
                        defaults={'description': s_desc, 'icon_name': s_icon, 'order': idx, 'is_visible': True},
                    )

        # 11. Education & Certifications
        education_entries = [
            {
                'entry_type': EducationCertification.EntryType.DEGREE,
                'institution': 'Makerere University Business School',
                'qualification': 'Bachelor of Human Resource Management',
                'course': 'Human Resource Management',
                'date_label': 'Graduated: 2019',
                'description': (
                    'Built a strong foundation in organizational psychology, talent management, '
                    'stakeholder communication, and people-centered problem solving.'
                ),
                'completion_status': EducationCertification.CompletionStatus.COMPLETED,
                'order': 1,
            },
            {
                'entry_type': EducationCertification.EntryType.TRAINING,
                'institution': 'Refactory Uganda',
                'qualification': 'Software Engineering Apprenticeship Program',
                'course': 'Apprenticeship Program',
                'date_label': '',
                'description': 'Practical software development and engineering workflow training.',
                'completion_status': EducationCertification.CompletionStatus.ONGOING,
                'order': 2,
            },
            {
                'entry_type': EducationCertification.EntryType.TRAINING,
                'institution': 'Cisco Networking Academy',
                'qualification': 'Ethical Hacker Training',
                'course': 'Ethical Hacking & Security Fundamentals',
                'date_label': '',
                'description': 'Cybersecurity awareness and ethical security assessment training.',
                'completion_status': EducationCertification.CompletionStatus.ONGOING,
                'order': 3,
            },
            {
                'entry_type': EducationCertification.EntryType.TRAINING,
                'institution': 'CodeQueen · SheCodes · Agility Africa',
                'qualification': 'Web Development, AI & Product Training Programs',
                'course': 'CodeQueen Cohort 14, SheCodes Plus & AI Training, Agility Africa',
                'date_label': '',
                'description': 'Structured technical training in frontend engineering, agile product delivery, and AI tooling.',
                'completion_status': EducationCertification.CompletionStatus.ONGOING,
                'order': 4,
            },
        ]
        if reset or not EducationCertification.objects.exists():
            for edu in education_entries:
                EducationCertification.objects.update_or_create(
                    institution=edu['institution'],
                    qualification=edu['qualification'],
                    defaults={**edu, 'status': PublishStatus.PUBLISHED, 'is_visible': True},
                )

        # 12. Social Links (Created unpublished with empty URLs until real links are entered in Admin)
        social_defaults = [
            (SocialLink.Platform.LINKEDIN, 'LinkedIn', 'linkedin', 1),
            (SocialLink.Platform.GITHUB, 'GitHub', 'github', 2),
            (SocialLink.Platform.X, 'X (Twitter)', 'twitter', 3),
        ]
        if not SocialLink.objects.exists():
            for platform, label, icon, order in social_defaults:
                SocialLink.objects.create(
                    platform=platform,
                    label=label,
                    url='',
                    icon_name=icon,
                    order=order,
                    is_visible=False,
                )

        self.stdout.write(self.style.SUCCESS('Successfully seeded Faith Akiror Portfolio CMS.'))
