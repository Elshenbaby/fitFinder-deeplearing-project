from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password

from matching.models import Application, Job
from matching.services import MIN_QUERY_CHARS

from .models import Profile

User = get_user_model()
FIELD = "ff-input"


def read_pdf_text(f):
    from pypdf import PdfReader
    reader = PdfReader(f)
    return "\n".join((page.extract_text() or "") for page in reader.pages)


class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"class": FIELD, "autofocus": True,
                                                                              "placeholder": "you@company.com"}))
    password = forms.CharField(label="Password", strip=False,
                               widget=forms.PasswordInput(attrs={"class": FIELD, "placeholder": "••••••••"}))

    def clean_username(self):
        return self.cleaned_data["username"].lower()


class SignupForm(forms.Form):
    role = forms.ChoiceField(choices=[(Profile.RECRUITER, "I'm hiring"), (Profile.CANDIDATE, "I'm looking for a job")],
                             widget=forms.RadioSelect)
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": FIELD,
                                                                              "placeholder": "Your name"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": FIELD, "placeholder": "you@example.com"}))
    company = forms.CharField(max_length=200, required=False,
                              widget=forms.TextInput(attrs={"class": FIELD, "placeholder": "Company you hire for"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"class": FIELD, "placeholder": "At least 8 characters"}),
                               min_length=8)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("An account with this email already exists. Sign in instead.")
        return email

    def clean(self):
        data = super().clean()
        if data.get("role") == Profile.RECRUITER:
            if not (data.get("company") or "").strip():
                self.add_error("company", "Recruiters need a company name.")
        else:
            data["company"] = ""          # job seekers have no company
        if data.get("password"):
            try:
                validate_password(data["password"])
            except forms.ValidationError as e:
                self.add_error("password", e)
        return data

    def save(self):
        d = self.cleaned_data
        first, _, last = d["full_name"].strip().partition(" ")
        user = User.objects.create_user(username=d["email"], email=d["email"], password=d["password"],
                                        first_name=first, last_name=last)
        Profile.objects.create(user=user, role=d["role"], company=(d.get("company") or "").strip())
        return authenticate(username=d["email"], password=d["password"])


class JobPostForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ["title", "company", "category", "location", "employment_type", "seniority", "salary_min",
                  "salary_max", "description"]
        widgets = {
            "title": forms.TextInput(attrs={"class": FIELD, "placeholder": "e.g. Senior Staff Accountant"}),
            "company": forms.TextInput(attrs={"class": FIELD}),
            "category": forms.TextInput(attrs={"class": FIELD, "list": "category-list",
                                               "placeholder": "e.g. ACCOUNTANT"}),
            "location": forms.TextInput(attrs={"class": FIELD, "placeholder": "e.g. Cairo · Hybrid, or Remote"}),
            "employment_type": forms.Select(attrs={"class": FIELD}),
            "seniority": forms.Select(attrs={"class": FIELD}),
            "salary_min": forms.NumberInput(attrs={"class": FIELD, "placeholder": "min / year"}),
            "salary_max": forms.NumberInput(attrs={"class": FIELD, "placeholder": "max / year"}),
            "description": forms.Textarea(attrs={"class": FIELD, "rows": 12,
                                                 "placeholder": "Paste the full job description: responsibilities, "
                                                                "requirements, skills..."}),
        }

    def clean_description(self):
        d = self.cleaned_data["description"].strip()
        if len(d) < MIN_QUERY_CHARS:
            raise forms.ValidationError("Write a longer description: the model needs some text to understand the role.")
        return d

    def clean_category(self):
        return self.cleaned_data["category"].strip().upper()

    def clean(self):
        data = super().clean()
        lo, hi = data.get("salary_min"), data.get("salary_max")
        if lo and hi and lo > hi:
            self.add_error("salary_max", "The maximum must be at least the minimum.")
        return data


class CVForm(forms.Form):
    headline = forms.CharField(max_length=200, required=False,
                               widget=forms.TextInput(attrs={"class": FIELD,
                                                             "placeholder": "e.g. Python developer · 4 years"}))
    category = forms.CharField(max_length=100, required=False,
                               widget=forms.TextInput(attrs={"class": FIELD, "list": "category-list",
                                                             "placeholder": "e.g. INFORMATION-TECHNOLOGY"}))
    location = forms.CharField(max_length=120, required=False,
                               widget=forms.TextInput(attrs={"class": FIELD, "placeholder": "City or Remote"}))
    cv_file = forms.FileField(required=False, label="CV as PDF",
                              widget=forms.ClearableFileInput(attrs={"accept": "application/pdf,.pdf",
                                                                     "data-max-mb": settings.FITFINDER_MAX_UPLOAD_MB,
                                                                     "class": "ff-file"}))
    cv_text = forms.CharField(required=False, label="…or paste your CV",
                              widget=forms.Textarea(attrs={"class": FIELD, "rows": 9,
                                                           "placeholder": "Experience, skills, education..."}))

    def clean_cv_file(self):
        f = self.cleaned_data.get("cv_file")
        if not f:
            return f
        if not f.name.lower().endswith(".pdf"):
            raise forms.ValidationError("Upload a PDF file.")
        if f.size > settings.FITFINDER_MAX_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(f"The PDF is larger than {settings.FITFINDER_MAX_UPLOAD_MB} MB.")
        try:
            self.pdf_text = read_pdf_text(f)
        except Exception:
            raise forms.ValidationError("Could not read this PDF.")
        f.seek(0)
        return f

    def clean_category(self):
        return self.cleaned_data["category"].strip().upper()

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        text = (data.get("cv_text") or "").strip() or getattr(self, "pdf_text", "").strip()
        if not data.get("cv_file") and not text:
            raise forms.ValidationError("Upload a PDF or paste your CV.")
        if len(text) < MIN_QUERY_CHARS:
            raise forms.ValidationError("We couldn't find enough text in the CV (a scanned PDF has no text layer). "
                                        "Paste the text instead.")
        data["text"] = text
        return data


class StatusForm(forms.Form):
    status = forms.ChoiceField(choices=Application.STATUS)


class TryForm(forms.Form):
    text = forms.CharField(min_length=MIN_QUERY_CHARS, max_length=20000)
    mode = forms.ChoiceField(choices=[("candidates", "candidates"), ("jobs", "jobs")], required=False)
