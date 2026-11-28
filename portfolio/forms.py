from django import forms


class ContactForm(forms.Form):
    """Validated, spam-protected contact form."""

    name = forms.CharField(
        max_length=120,
        min_length=2,
        strip=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Your full name',
            'autocomplete': 'name',
            'required': True,
        }),
    )
    email = forms.EmailField(
        max_length=160,
        widget=forms.EmailInput(attrs={
            'placeholder': 'you@example.com',
            'autocomplete': 'email',
            'required': True,
        }),
    )
    subject = forms.CharField(
        max_length=180,
        min_length=3,
        strip=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Project inquiry, role, or collaboration',
            'required': True,
        }),
    )
    message = forms.CharField(
        min_length=10,
        max_length=4000,
        strip=True,
        widget=forms.Textarea(attrs={
            'rows': 5,
            'placeholder': 'Tell me about your project, role, timeline, or how we can collaborate...',
            'required': True,
        }),
    )
    # Honeypot anti-spam field — hidden from human visitors via CSS and aria-hidden
    website = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'tabindex': '-1',
            'autocomplete': 'off',
            'aria-hidden': 'true',
        }),
    )

    def clean_subject(self):
        subject = self.cleaned_data['subject']
        if '\n' in subject or '\r' in subject:
            raise forms.ValidationError('Subject cannot contain line breaks.')
        return subject

    def clean_website(self):
        honeypot = self.cleaned_data.get('website', '')
        if honeypot:
            raise forms.ValidationError('Automated spam submission detected.')
        return honeypot
