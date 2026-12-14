from django import forms
from django.conf import settings

from .models import Job
from .services import MIN_QUERY_CHARS

INPUT = ("w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm shadow-sm "
         "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500")


def read_pdf_text(f):
    from pypdf import PdfReader
    reader = PdfReader(f)
    return "\n".join((page.extract_text() or "") for page in reader.pages)


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ["title", "company", "description"]
        widgets = {
            "title": forms.TextInput(attrs={"class": INPUT, "placeholder": "e.g. Staff Accountant"}),
            "company": forms.TextInput(attrs={"class": INPUT, "placeholder": "optional"}),
            "description": forms.Textarea(attrs={"class": INPUT, "rows": 8,
                                                 "placeholder": "Paste the full job description"}),
        }

    def clean_description(self):
        d = self.cleaned_data["description"].strip()
        if len(d) < MIN_QUERY_CHARS:
            raise forms.ValidationError("Paste a longer job description.")
        return d


class CandidateUploadForm(forms.Form):
    name = forms.CharField(max_length=200, widget=forms.TextInput(attrs={"class": INPUT,
                                                                         "placeholder": "Candidate name"}))
    category = forms.CharField(max_length=100, required=False,
                               widget=forms.TextInput(attrs={"class": INPUT, "list": "category-list",
                                                             "placeholder": "optional, e.g. ACCOUNTANT"}))
    cv_file = forms.FileField(required=False, label="CV as PDF",
                              widget=forms.ClearableFileInput(attrs={"accept": "application/pdf,.pdf",
                                                                     "class": "text-sm"}))
    cv_text = forms.CharField(required=False, label="...or paste the CV text",
                              widget=forms.Textarea(attrs={"class": INPUT, "rows": 6}))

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

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        text = (data.get("cv_text") or "").strip() or getattr(self, "pdf_text", "").strip()
        if not data.get("cv_file") and not text:
            raise forms.ValidationError("Upload a PDF or paste the CV text.")
        if len(text) < MIN_QUERY_CHARS:
            raise forms.ValidationError("Could not find enough text in the CV (a scanned PDF has no text "
                                        "layer). Paste the CV text instead.")
        data["text"] = text
        return data


class QuickMatchForm(forms.Form):
    MODES = [("candidates", "Find candidates for a job"), ("jobs", "Find jobs for a CV")]
    mode = forms.ChoiceField(choices=MODES, initial="candidates", widget=forms.RadioSelect)
    text = forms.CharField(widget=forms.Textarea(attrs={"class": INPUT, "rows": 9}))
    k = forms.IntegerField(min_value=5, max_value=50, initial=10)
    category = forms.CharField(required=False)
