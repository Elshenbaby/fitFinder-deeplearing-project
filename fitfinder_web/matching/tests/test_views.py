"""Tests for the portal (landing, auth, recruiter, candidate and admin sides) with the fake engine."""
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

from matching.index import job_index
from matching.models import Application, Candidate, Job
from matching.services import create_candidate, create_job
from portal.demo import DEMO_PASSWORD
from portal.models import Profile

from .fakes import FakeEngineTestCase
from .test_engine_index import CVS, JOB

User = get_user_model()
PY_CV = ("Backend developer: Python, Django and Flask REST APIs, PostgreSQL, Docker, AWS and Git. "
         "Wrote tests with pytest and deployed with CI/CD.")


def make_pdf(text):
    """A minimal one-page PDF with a text layer (enough for pypdf to extract the text)."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % off for off in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def make_user(email, role, company="", **extra):
    u = User.objects.create_user(username=email, email=email, password="pw-12345678", first_name="Test", **extra)
    Profile.objects.create(user=u, role=role, company=company)
    return u


class PortalTestCase(FakeEngineTestCase):
    def setUp(self):
        super().setUp()
        self.cands = [create_candidate(name=n, category=c, cv_text=t) for n, c, t in CVS]
        self.recruiter = make_user("rec@example.com", Profile.RECRUITER, "Acme")
        self.seeker = make_user("seek@example.com", Profile.CANDIDATE)
        self.admin = make_user("ops@example.com", Profile.ADMIN, is_staff=True, is_superuser=True)
        self.job = create_job(title=JOB[0], company="Acme", description=JOB[1], category="ACCOUNTANT",
                              owner=self.recruiter)


class PublicTests(PortalTestCase):
    def test_landing_and_footer(self):
        r = self.client.get("/")
        self.assertContains(r, "Hire by")
        self.assertContains(r, "Decision support only: a person makes the final hiring decision.")
        self.assertContains(r, "Created by")
        self.assertContains(r, "Mohamed Elshenbaby")
        self.assertContains(r, "https://www.linkedin.com/in/mohamed-el-shenbaby-433a06244/")

    def test_public_pages(self):
        for url in ["/map.json", reverse("login"), reverse("login") + "?as=candidate", reverse("signup")]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_try_it_shows_scores_but_no_cv_text(self):
        r = self.client.post(reverse("try_it"), {"text": JOB[1], "mode": "candidates"}, HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Ana")                 # anonymous demo hides names and CV text
        self.assertContains(r, "0.")                     # raw cosine score is shown

    def test_try_it_short_text(self):
        r = self.client.post(reverse("try_it"), {"text": "too short"})
        self.assertContains(r, "at least")

    def test_skills_preview(self):
        r = self.client.post(reverse("skills_preview"), {"description": "We need Python, Django and SQL."})
        self.assertContains(r, "django")

    def test_signed_out_users_are_sent_to_login(self):
        for name in ["r_dashboard", "c_dashboard", "ops_dashboard"]:
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("login"), r["Location"])


class AuthTests(PortalTestCase):
    def test_signup_recruiter_needs_company(self):
        r = self.client.post(reverse("signup"), {"role": "recruiter", "full_name": "Rae Lee",
                                                 "email": "rae@example.com", "password": "correct-horse-9"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="rae@example.com").exists())

    def test_signup_recruiter(self):
        r = self.client.post(reverse("signup"), {"role": "recruiter", "full_name": "Rae Lee", "company": "Lee & Co",
                                                 "email": "Rae@Example.com", "password": "correct-horse-9"})
        self.assertRedirects(r, reverse("r_dashboard"))
        self.assertEqual(User.objects.get(username="rae@example.com").profile.company, "Lee & Co")

    def test_candidate_never_gets_a_company(self):
        self.client.post(reverse("signup"), {"role": "candidate", "full_name": "Sam Doe", "company": "Sneaky Inc",
                                             "email": "sam2@example.com", "password": "correct-horse-9"})
        self.assertEqual(User.objects.get(username="sam2@example.com").profile.company, "")

    def test_signup_page_has_separate_fields_per_side(self):
        r = self.client.get(reverse("signup") + "?as=candidate")
        self.assertContains(r, 'data-role="candidate"')
        self.assertContains(r, 'data-for="recruiter" id="company-field"')
        self.assertContains(r, "Continue to my CV")
        self.assertContains(r, "Start hiring")

    def test_signup_candidate_goes_to_onboarding(self):
        r = self.client.post(reverse("signup"), {"role": "candidate", "full_name": "Sam Doe",
                                                 "email": "sam@example.com", "password": "correct-horse-9"})
        self.assertRedirects(r, reverse("c_dashboard"), target_status_code=302)
        self.assertRedirects(self.client.get(reverse("c_dashboard")), reverse("c_onboarding"))

    def test_duplicate_email_rejected(self):
        r = self.client.post(reverse("signup"), {"role": "candidate", "full_name": "X", "email": "seek@example.com",
                                                 "password": "correct-horse-9"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.filter(username="seek@example.com").count(), 1)

    def test_login_redirects_by_role(self):
        for user, home in [(self.recruiter, "r_dashboard"), (self.admin, "ops_dashboard")]:
            r = self.client.post(reverse("login"), {"username": user.username, "password": "pw-12345678"})
            self.assertRedirects(r, reverse(home), fetch_redirect_response=False)
            self.client.post(reverse("logout"))

    def test_role_isolation(self):
        self.client.force_login(self.recruiter)
        self.assertEqual(self.client.get(reverse("c_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("ops_dashboard")).status_code, 403)
        self.client.force_login(self.seeker)
        self.assertEqual(self.client.get(reverse("r_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("ops_users")).status_code, 403)

    def test_demo_login_without_seed(self):
        r = self.client.post(reverse("demo_login", args=["recruiter"]))
        self.assertRedirects(r, reverse("login"))


class RecruiterTests(PortalTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.recruiter)

    def test_dashboard(self):
        r = self.client.get(reverse("r_dashboard"))
        self.assertContains(r, "Staff Accountant")

    def test_post_job(self):
        r = self.client.post(reverse("r_job_new"), {
            "title": "Python Developer", "company": "Acme", "category": "information-technology", "location": "Remote",
            "employment_type": "full-time", "seniority": "mid", "salary_min": 50000, "salary_max": 70000,
            "description": "Python developer for Django REST API services, PostgreSQL, Docker and AWS."})
        job = Job.objects.get(title="Python Developer")
        self.assertRedirects(r, reverse("r_job", args=[job.pk]))
        self.assertEqual(job.owner, self.recruiter)
        self.assertEqual(job.category, "INFORMATION-TECHNOLOGY")
        self.assertIn("django", job.skills)
        self.assertIsNotNone(job.vector)

    def test_post_job_validation(self):
        r = self.client.post(reverse("r_job_new"), {"title": "X", "description": "short", "salary_min": 9,
                                                    "salary_max": 1, "employment_type": "full-time",
                                                    "seniority": "mid"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Job.objects.filter(title="X").exists())

    def test_workspace_ranks_the_pool(self):
        r = self.client.get(reverse("r_job", args=[self.job.pk]))
        self.assertContains(r, "Ana")
        body = r.content.decode()
        self.assertLess(body.index("Ana"), body.index("Cara"))     # accountant CV ranks above the nurse
        self.assertContains(r, "gaap")                                # "Why this match?" matched skills

    def test_workspace_htmx_partial_and_filters(self):
        r = self.client.get(reverse("r_job", args=[self.job.pk]), {"partial": "matches", "k": 5,
                                                                    "category": "HEALTHCARE"}, HTTP_HX_REQUEST="true")
        self.assertContains(r, "Cara")
        self.assertNotContains(r, "Ana")
        self.assertNotContains(r, "<html")

    def test_invite_and_move_status(self):
        ana = self.cands[0]
        self.client.post(reverse("r_invite", args=[self.job.pk, ana.pk]), HTTP_HX_REQUEST="true")
        app = Application.objects.get(job=self.job, candidate=ana)
        self.assertEqual((app.origin, app.status), ("invited", "shortlisted"))
        r = self.client.post(reverse("r_set_status", args=[app.pk]), {"status": "interview"}, HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 200)
        app.refresh_from_db()
        self.assertEqual(app.status, "interview")

    def test_note_on_candidate(self):
        ana = self.cands[0]
        self.client.post(reverse("r_invite", args=[self.job.pk, ana.pk]))
        self.client.post(reverse("r_candidate", args=[self.job.pk, ana.pk]), {"note": "Call on Monday"})
        self.assertEqual(Application.objects.get(job=self.job, candidate=ana).note, "Call on Monday")

    def test_cannot_touch_other_recruiters_jobs(self):
        other = make_user("other@example.com", Profile.RECRUITER, "Other")
        job = create_job(title="Nurse", description=CVS[2][2] + " Hiring now.", owner=other)
        self.assertEqual(self.client.get(reverse("r_job", args=[job.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("r_job_toggle", args=[job.pk])).status_code, 404)

    def test_close_job_hides_it_from_candidates(self):
        self.assertIn(self.job.pk, [pk for pk, _ in job_index().search(self.job.vector, k=5)])
        self.client.post(reverse("r_job_toggle", args=[self.job.pk]))
        self.job.refresh_from_db()
        self.assertFalse(self.job.is_active)
        self.assertNotIn(self.job.pk, [pk for pk, _ in job_index().search(self.job.vector, k=5)])

    def test_talent_search(self):
        r = self.client.post(reverse("r_search"), {"text": "Python developer with Django REST API and Docker "
                                                           "experience", "k": 5}, HTTP_HX_REQUEST="true")
        self.assertContains(r, "Ben")
        self.assertNotContains(r, "<html")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class CandidateTests(PortalTestCase):
    @classmethod
    def tearDownClass(cls):
        from django.conf import settings
        shutil.rmtree(settings.MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.client.force_login(self.seeker)
        self.py_job = create_job(title="Backend Developer", company="Byte", category="INFORMATION-TECHNOLOGY",
                                 description="Backend developer: Python, Django REST APIs, PostgreSQL and Docker.")

    def onboard(self, **extra):
        data = {"headline": "Backend developer", "category": "INFORMATION-TECHNOLOGY", "location": "Cairo",
                "cv_text": PY_CV, **extra}
        return self.client.post(reverse("c_onboarding"), data)

    def test_onboarding_with_text(self):
        self.assertRedirects(self.onboard(), reverse("c_dashboard"))
        cand = Candidate.objects.get(user=self.seeker)
        self.assertIn("django", cand.skills)
        self.assertEqual(cand.source, "upload")

    def test_onboarding_with_pdf(self):
        pdf = SimpleUploadedFile("cv.pdf", make_pdf("Python developer with Django REST APIs and Docker"),
                                 content_type="application/pdf")
        self.assertRedirects(self.onboard(cv_text="", cv_file=pdf), reverse("c_dashboard"))
        self.assertIn("django", Candidate.objects.get(user=self.seeker).skills)

    def test_interrupted_upload_gets_a_friendly_page(self):
        from django.test import Client
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.seeker)
        pdf = SimpleUploadedFile("cv.pdf", make_pdf("Python developer"), content_type="application/pdf")
        r = c.post(reverse("c_onboarding"), {"headline": "x", "cv_file": pdf})     # no CSRF token in the body
        self.assertContains(r, "upload was cut off", status_code=403)
        self.assertFalse(Candidate.objects.filter(user=self.seeker).exists())

    def test_onboarding_form_is_guarded_against_double_submit(self):
        r = self.client.get(reverse("c_onboarding"))
        self.assertContains(r, 'data-busy="Reading your CV…"')
        self.assertContains(r, 'data-max-mb="5"')

    def test_onboarding_needs_text_or_pdf(self):
        r = self.onboard(cv_text="")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Candidate.objects.filter(user=self.seeker).exists())

    def test_dashboard_ranks_jobs(self):
        self.onboard()
        r = self.client.get(reverse("c_dashboard"))
        body = r.content.decode()
        self.assertIn("Backend Developer", body)
        self.assertLess(body.index("Backend Developer"), body.index("Staff Accountant"))

    def test_jobs_board_and_filters(self):
        self.onboard()
        self.assertContains(self.client.get(reverse("c_jobs")), "Backend Developer")
        r = self.client.get(reverse("c_jobs"), {"category": "ACCOUNTANT"}, HTTP_HX_REQUEST="true")
        self.assertContains(r, "Staff Accountant")
        self.assertNotContains(r, "Backend Developer")

    def test_apply_once(self):
        self.onboard()
        for _ in range(2):
            self.client.post(reverse("c_apply", args=[self.py_job.pk]), HTTP_HX_REQUEST="true")
        self.assertEqual(Application.objects.filter(job=self.py_job).count(), 1)
        self.assertContains(self.client.get(reverse("c_applications")), "Backend Developer")

    def test_closed_job_cannot_be_applied_to(self):
        self.onboard()
        self.py_job.is_active = False
        self.py_job.save()
        self.assertEqual(self.client.post(reverse("c_apply", args=[self.py_job.pk])).status_code, 404)

    def test_recruiter_sees_applicant(self):
        self.onboard()
        self.client.post(reverse("c_apply", args=[self.job.pk]))
        self.client.force_login(self.recruiter)
        r = self.client.get(reverse("r_job", args=[self.job.pk]), {"tab": "pipeline"})
        self.assertContains(r, "Test")


class AdminSideTests(PortalTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_pages(self):
        for url in [reverse("ops_dashboard"), reverse("ops_users"), reverse("ops_users") + "?role=candidate",
                    reverse("ops_jobs"), reverse("ops_jobs") + "?state=open&q=staff", reverse("ops_candidates"),
                    reverse("ops_candidate", args=[self.cands[0].pk]), "/admin/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_toggle_user_but_not_self(self):
        self.client.post(reverse("ops_user_toggle", args=[self.seeker.pk]))
        self.seeker.refresh_from_db()
        self.assertFalse(self.seeker.is_active)
        self.client.post(reverse("ops_user_toggle", args=[self.admin.pk]))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_admin_can_open_recruiter_pages(self):
        self.assertEqual(self.client.get(reverse("r_job", args=[self.job.pk])).status_code, 200)


class SeedDemoTests(FakeEngineTestCase):
    def test_seed_is_idempotent_and_reset_only_touches_demo_rows(self):
        for n, c, t in CVS:
            create_candidate(name=n, category=c, cv_text=t, source="kaggle")
        quiet = {"per_category": 1, "stdout": open("/dev/null", "w"), "stderr": open("/dev/null", "w")}
        call_command("seed_demo", **quiet)
        rec = User.objects.get(username="recruiter@fitfinder.demo")
        self.assertTrue(rec.check_password(DEMO_PASSWORD))
        self.assertEqual(Job.objects.filter(owner=rec).count(), 12)
        self.assertTrue(User.objects.get(username="admin@fitfinder.demo").is_staff)
        self.assertTrue(Candidate.objects.filter(user__username="candidate@fitfinder.demo").exists())
        self.assertTrue(Application.objects.exists())
        n_jobs, n_users = Job.objects.count(), User.objects.count()

        call_command("seed_demo", **quiet)                       # re-running adds nothing
        self.assertEqual((Job.objects.count(), User.objects.count()), (n_jobs, n_users))

        call_command("seed_demo", reset=True, **quiet)           # reset recreates demo rows only
        self.assertEqual((Job.objects.count(), User.objects.count()), (n_jobs, n_users))
        self.assertEqual(Candidate.objects.filter(source="kaggle").count(), 3)

        r = self.client.post(reverse("demo_login", args=["candidate"]))
        self.assertRedirects(r, reverse("c_dashboard"))
