"""End-to-end check of the whole site in a real browser (your installed Google Chrome, headless).

Run it against a server that uses a *copy* of the database, because it creates users, jobs and applications:

    cp db.sqlite3 /tmp/e2e.sqlite3
    FITFINDER_DB=/tmp/e2e.sqlite3 python manage.py runserver 8011
    python e2e/run_e2e.py --base http://127.0.0.1:8011 --shots /tmp/ff-shots

Needs `pip install playwright` (inside the venv) and Google Chrome; no browser download.
Every page is also checked for JavaScript errors and failed requests.
"""
import argparse
import os
import re
import sys
import time
import traceback

from playwright.sync_api import expect, sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

PASSWORD = "fitfinder-demo"
CV_TEXT = ("Backend developer with 3 years of experience. Built REST APIs in Python with Django and Flask, "
           "PostgreSQL and SQL, Docker, AWS and Git. Wrote tests with pytest and worked in an agile team.")
JOB_TEXT = ("Senior Staff Accountant\nWe need an accountant for month-end close, reconciliations, accounts payable, "
            "general ledger and GAAP reporting. Experience with QuickBooks, SAP and Excel. CPA preferred.")

results, problems = [], []
expected_status = set()     # (path, status) pairs a test triggers on purpose


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("  PASS " if ok else "  FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""), flush=True)
    return ok


def step(title):
    print(f"\n== {title}", flush=True)


def watch(page, label):
    def on_console(msg):
        if msg.type != "error":
            return
        url = (msg.location or {}).get("url", "")
        path = re.sub(r"^https?://[^/]+", "", url).split("?")[0]
        status = re.search(r"status of (\d+)", msg.text)
        if status and (path, int(status.group(1))) in expected_status:
            return                                   # a 403 the test asked for on purpose
        if "unload is not allowed" in msg.text and "/admin/" in page.url:
            return                                   # Chrome notice about Django's own admin script, not FitFinder
        problems.append((label, "console", f"{msg.text[:200]} @ {page.url}"))

    def on_response(r):
        path = re.sub(r"^https?://[^/]+", "", r.url)
        if r.status >= 400 and (path.split("?")[0], r.status) not in expected_status:
            problems.append((label, f"HTTP {r.status}", path))

    page.on("console", on_console)
    page.on("pageerror", lambda e: problems.append((label, "pageerror", str(e)[:300])))
    page.on("response", on_response)
    return page


def no_h_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


def shot(page, shots, name, full=True):
    if shots:
        page.screenshot(path=os.path.join(shots, f"{name}.png"), full_page=full)


def make_pdf_bytes():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django
    django.setup()
    from matching.tests.test_views import make_pdf
    return make_pdf("Python developer with Django REST APIs PostgreSQL Docker and AWS experience")


def run(base, shots, headed):
    stamp = str(int(time.time()))
    cand_email, rec_email = f"e2e.cand.{stamp}@example.com", f"e2e.rec.{stamp}@example.com"
    pdf_path = os.path.join(shots or "/tmp", "e2e-cv.pdf")
    with open(pdf_path, "wb") as fh:
        fh.write(make_pdf_bytes())

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=not headed)

        def new_page(label, **kw):
            ctx = browser.new_context(viewport=kw.pop("viewport", {"width": 1366, "height": 900}), **kw)
            ctx.set_default_timeout(20000)
            return watch(ctx.new_page(), label)

        # ------------------------------------------------------------ public
        step("Landing page (signed out)")
        pg = new_page("public")
        pg.goto(base + "/")
        check("landing loads with headline", pg.get_by_text("not keywords").first.is_visible())
        check("footer disclaimer", pg.get_by_text("Decision support only: a person makes the final hiring decision.").count() > 0)
        pg.wait_for_function("document.querySelectorAll('#map-legend *').length > 0", timeout=20000)
        check("embedding map legend filled from /map.json", pg.locator("#map-legend > *").count() > 0)
        check("no horizontal scroll (desktop)", no_h_scroll(pg))
        shot(pg, shots, "01-landing", full=False)
        pg.locator("#try textarea[name=text]").fill(JOB_TEXT)
        pg.locator("#try form button[type=submit], #try form button:not([type])").first.click()
        pg.wait_for_function("document.querySelector('#try-results') && /0\\.\\d{3}/.test(document.querySelector('#try-results').innerText)")
        check("'Try it' returns scored matches without signing in", True)
        check("'Try it' hides CV names", "CV #" not in pg.locator("#try-results").inner_text())
        shot(pg, shots, "02-landing-try")

        step("Sign-in page")
        pg.goto(base + "/login/")
        pg.fill("input[name=username]", "nobody@example.com")
        pg.fill("input[name=password]", "wrong-password")
        pg.locator("form button[type=submit], form button:not([type])").first.click()
        pg.wait_for_load_state()
        check("wrong password shows an error", pg.locator(".ff-error, [role=alert], .errorlist").count() > 0
              or "correct" in pg.content().lower())
        check("demo buttons on sign-in page", pg.locator("form[action='/demo/recruiter/']").count() > 0)

        step("Mobile layout (390 px)")
        mob = new_page("mobile", viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        for path in ["/", "/login/", "/signup/?as=candidate"]:
            mob.goto(base + path)
            check(f"no horizontal scroll on {path} (mobile)", no_h_scroll(mob))
        mob.goto(base + "/")
        shot(mob, shots, "03-landing-mobile", full=False)
        mob.context.close()

        # ------------------------------------------------------------ candidate sign-up
        step("Sign up as a job seeker")
        pg.goto(base + "/signup/?as=candidate")
        company = pg.locator("#company-field")
        check("candidate sign-up hides the Company field", not company.is_visible())
        check("candidate sign-up button says 'Continue to my CV'", pg.get_by_role("button", name="Continue to my CV").is_visible())
        check("'Start hiring' button hidden for candidates", not pg.get_by_role("button", name="Start hiring").is_visible())
        shot(pg, shots, "04-signup-candidate", full=False)
        pg.locator("input[name=role][value=recruiter]").check(force=True)
        check("switching to recruiter shows Company", company.is_visible())
        check("switching to recruiter shows 'Start hiring'", pg.get_by_role("button", name="Start hiring").is_visible())
        shot(pg, shots, "05-signup-recruiter", full=False)
        pg.locator("input[name=role][value=candidate]").check(force=True)
        check("switching back hides Company again", not company.is_visible())
        pg.fill("input[name=full_name]", "Eve Tester")
        pg.fill("input[name=email]", cand_email)
        pg.fill("input[name=password]", "short")
        pg.get_by_role("button", name="Continue to my CV").click()
        pg.wait_for_load_state()
        check("short password rejected", "/signup/" in pg.url and pg.locator(".ff-error").count() > 0)
        pg.fill("input[name=password]", "correct-horse-9")
        pg.get_by_role("button", name="Continue to my CV").click()
        pg.wait_for_url(re.compile(r"/me/start/"))
        check("new candidate lands on 'Add your CV'", "/me/start/" in pg.url)

        step("Onboarding: add a CV")
        pg.fill("textarea[name=cv_text]", CV_TEXT)
        pg.wait_for_function("document.querySelector('#skills-live').innerText.toLowerCase().includes('django')")
        check("live skills preview finds 'django'", True)
        pg.set_input_files("input[name=cv_file]", pdf_path)
        pg.wait_for_function("document.querySelector('[data-file-msg]').dataset.state === 'ok'")
        check("PDF checked before upload ('ready')", "ready" in pg.locator("[data-file-msg]").inner_text())
        pg.set_input_files("input[name=cv_file]", [])
        pg.fill("input[name=headline]", "Backend developer")
        pg.fill("input[name=location]", "Cairo")
        pg.locator("input[name=category]").fill("INFORMATION-TECHNOLOGY")
        shot(pg, shots, "06-onboarding")
        btn = pg.get_by_role("button", name="Find my jobs")
        btn.click()
        pg.wait_for_url(re.compile(r"/me/$"))
        check("CV saved, candidate dashboard opens", pg.url.endswith("/me/"))
        check("dashboard shows scored job matches", re.search(r"0\.\d{3}", pg.inner_text("main")) is not None)
        shot(pg, shots, "07-candidate-dashboard")

        step("Candidate: job board, job page, apply")
        pg.goto(base + "/me/jobs/")
        n_cards = pg.locator("#job-results a[href*='/me/jobs/']").count()
        check("job board lists jobs", n_cards > 0, f"{n_cards} links")
        pg.fill("#q", "python")
        pg.wait_for_timeout(1200)
        check("search filter updates results via HTMX", "python" in pg.inner_text("#job-results").lower())
        pg.fill("#q", "")
        pg.locator("input[name=sort][value=new]").check(force=True)
        pg.wait_for_timeout(1000)
        check("sort control works", pg.locator("#job-results a[href*='/me/jobs/']").count() > 0)
        shot(pg, shots, "08-candidate-jobs")
        pg.locator("#job-results a[href*='/me/jobs/']").first.click()
        pg.wait_for_url(re.compile(r"/me/jobs/\d+/"))
        job_url = pg.url
        check("job page shows a fit score", re.search(r"0\.\d{3}", pg.inner_text("main")) is not None)
        apply_btn = pg.locator("#apply-box button")
        if apply_btn.count():
            apply_btn.first.click()
            pg.wait_for_function("!document.querySelector('#apply-box button') || document.querySelector('#apply-box').innerText.toLowerCase().includes('appl')")
        check("apply works (HTMX)", "appl" in pg.inner_text("#apply-box").lower())
        shot(pg, shots, "09-candidate-job")
        pg.goto(base + "/me/applications/")
        check("application listed", pg.locator("main").get_by_text(re.compile("Applied", re.I)).count() > 0)
        shot(pg, shots, "10-candidate-applications")
        pg.goto(base + "/me/profile/")
        pg.fill("input[name=headline]", "Backend developer (Django)")
        pg.get_by_role("button").filter(has_text=re.compile("save", re.I)).first.click()
        pg.wait_for_load_state()
        check("profile saves", pg.locator("input[name=headline]").count() == 0
              or pg.locator("input[name=headline]").input_value() == "Backend developer (Django)")

        step("Candidate cannot open recruiter/admin pages")
        expected_status.update({("/hire/", 403), ("/ops/", 403)})
        r = pg.goto(base + "/hire/")
        check("/hire/ is 403 for candidates", r.status == 403)
        r = pg.goto(base + "/ops/")
        check("/ops/ is 403 for candidates", r.status == 403)

        step("Sign out from the menu")
        pg.goto(base + "/me/")
        pg.locator("header details summary, nav details summary, details summary").first.click()
        pg.get_by_role("button", name=re.compile("sign out", re.I)).first.click()
        pg.wait_for_load_state()
        check("signed out back to landing", pg.url.rstrip("/") == base.rstrip("/"))
        pg.context.close()

        # ------------------------------------------------------------ recruiter sign-up
        step("Sign up as a recruiter")
        rp = new_page("recruiter")
        rp.goto(base + "/signup/?as=recruiter")
        check("recruiter sign-up shows Company", rp.locator("#company-field").is_visible())
        rp.fill("input[name=full_name]", "Rex Recruiter")
        rp.fill("input[name=email]", rec_email)
        rp.fill("input[name=password]", "correct-horse-9")
        rp.get_by_role("button", name="Start hiring").click()
        rp.wait_for_load_state()
        check("company required for recruiters", "/signup/" in rp.url and rp.locator(".ff-error").count() > 0)
        rp.fill("input[name=company]", "E2E Ledger Co")
        rp.fill("input[name=password]", "correct-horse-9")
        rp.get_by_role("button", name="Start hiring").click()
        rp.wait_for_url(re.compile(r"/hire/$"))
        check("recruiter lands on hiring dashboard", rp.url.endswith("/hire/"))
        shot(rp, shots, "11-recruiter-dashboard-empty")

        step("Post a job")
        rp.goto(base + "/hire/jobs/new/")
        check("company prefilled", rp.locator("input[name=company]").input_value() == "E2E Ledger Co")
        rp.fill("input[name=title]", "Senior Staff Accountant")
        rp.locator("input[name=category]").fill("ACCOUNTANT")
        rp.fill("input[name=location]", "Cairo")
        rp.fill("input[name=salary_min]", "40000")
        rp.fill("input[name=salary_max]", "55000")
        rp.fill("textarea[name=description]", JOB_TEXT)
        rp.wait_for_function("document.querySelector('#skills-live').innerText.toLowerCase().includes('gaap')")
        check("live skills preview on job form", True)
        shot(rp, shots, "12-job-form")
        rp.get_by_role("button").filter(has_text=re.compile("publish|post", re.I)).first.click()
        rp.wait_for_url(re.compile(r"/hire/jobs/\d+/$"))
        job_path = re.sub(r"^https?://[^/]+", "", rp.url)
        check("job published, workspace opens", True)
        body = rp.inner_text("#matches")
        check("pool ranked immediately with cosine scores", re.search(r"0\.\d{3}", body) is not None)
        check("top matches are accountants", "ACCOUNTANT" in body.upper())
        check("'Why this match?' with matched skills", "why this match" in rp.content().lower())
        shot(rp, shots, "13-job-workspace")

        n_before = rp.locator("#matches li.card").count()
        rp.locator("input[name=k]").evaluate("(el) => { el.value = 25; el.dispatchEvent(new Event('input', {bubbles:true})); el.dispatchEvent(new Event('change', {bubbles:true})); }")
        rp.wait_for_timeout(1500)
        n_after = rp.locator("#matches li.card").count()
        check("k slider reloads more matches (HTMX)", n_after > n_before, f"{n_before} -> {n_after}")
        rp.select_option("form[hx-get] select[name=category]", "HEALTHCARE")
        rp.wait_for_timeout(1500)
        check("category filter narrows matches", "HEALTHCARE" in rp.inner_text("#matches").upper())
        rp.select_option("form[hx-get] select[name=category]", "")
        rp.wait_for_timeout(1500)

        invite = rp.locator("#matches button[hx-post*='/invite/']").first
        invite.click()
        rp.wait_for_timeout(1000)
        check("invite to pipeline (HTMX)", rp.locator("#matches").get_by_text("In pipeline").count() > 0)

        rp.goto(base + job_path + "?tab=pipeline")
        check("pipeline board shows the invited candidate", rp.locator("#board select[name=status]").count() > 0)
        rp.locator("#board select[name=status]").first.select_option("interview")
        rp.wait_for_timeout(1200)
        check("status change moves the card (HTMX)", "interview" in rp.inner_text("#board").lower())
        shot(rp, shots, "14-pipeline")

        rp.goto(base + job_path)
        rp.locator("#matches a[href*='/candidates/']").first.click()
        rp.wait_for_url(re.compile(r"/candidates/\d+/"))
        check("candidate page shows CV and score", re.search(r"0\.\d{3}", rp.inner_text("main")) is not None)
        if rp.locator("#note").count():
            rp.fill("#note", "Strong GAAP background. Call Monday.")
            rp.locator("#note").evaluate("(el) => el.form && (el.form.requestSubmit ? el.form.requestSubmit() : el.form.submit())")
            rp.wait_for_timeout(1200)
            check("private note saved", "saved" in rp.inner_text("main").lower())
        shot(rp, shots, "15-recruiter-candidate")

        rp.goto(base + job_path + "edit/")
        rp.fill("input[name=title]", "Senior Staff Accountant (IFRS)")
        rp.get_by_role("button").filter(has_text=re.compile("save|update", re.I)).first.click()
        rp.wait_for_url(re.compile(r"/hire/jobs/\d+/$"))
        check("edit job saves", "IFRS" in rp.inner_text("main"))
        rp.get_by_role("button", name=re.compile("close", re.I)).first.click()
        rp.wait_for_load_state()
        check("close job", rp.get_by_role("button", name=re.compile("reopen", re.I)).count() > 0)
        rp.get_by_role("button", name=re.compile("reopen", re.I)).first.click()
        rp.wait_for_load_state()
        check("reopen job", rp.get_by_role("button", name=re.compile("close", re.I)).count() > 0)

        step("Talent search")
        rp.goto(base + "/hire/search/")
        rp.fill("textarea[name=text]", "Python developer for Django REST APIs, PostgreSQL, Docker and AWS")
        rp.get_by_role("button").filter(has_text=re.compile("search|rank|find", re.I)).first.click()
        rp.wait_for_function("/0\\.\\d{3}/.test(document.querySelector('#search-results').innerText)")
        check("talent search ranks the pool", True)
        shot(rp, shots, "16-talent-search")
        rp.goto(base + "/hire/")
        check("dashboard lists the new job", "IFRS" in rp.inner_text("main"))
        expected_status.update({("/me/", 403)})
        r = rp.goto(base + "/me/")
        check("/me/ is 403 for recruiters", r.status == 403)
        rp.context.close()

        # ------------------------------------------------------------ demo accounts
        step("Demo recruiter (button on landing)")
        dp = new_page("demo-recruiter")
        dp.goto(base + "/")
        dp.locator("form[action='/demo/recruiter/'] button").first.click()
        dp.wait_for_url(re.compile(r"/hire/$"))
        check("demo recruiter dashboard", "Cedarline" in dp.content())
        dp.locator("main a[href*='/hire/jobs/']").filter(has_text=re.compile("Accountant|Analyst|Specialist")).first.click()
        dp.wait_for_url(re.compile(r"/hire/jobs/\d+/"))
        dp.goto(dp.url.split("?")[0] + "?tab=pipeline")
        check("demo job has a pipeline", dp.locator("#board select[name=status]").count() > 0)
        shot(dp, shots, "17-demo-recruiter-pipeline")
        dp.context.close()

        step("Demo candidate (button on sign-in page)")
        dc = new_page("demo-candidate")
        dc.goto(base + "/login/")
        dc.locator("form[action='/demo/candidate/'] button").first.click()
        dc.wait_for_url(re.compile(r"/me/$"))
        check("demo candidate sees the recruiter invite", "added you to a shortlist" in dc.inner_text("main"))
        check("skills-to-add chart present", dc.locator(".hbar").count() > 0)
        dc.locator(".hbar").first.hover()
        dc.wait_for_timeout(300)
        check("chart tooltip on hover", dc.locator(".tip").first.is_visible() if dc.locator(".tip").count() else False)
        shot(dc, shots, "18-demo-candidate")
        dc.goto(base + "/me/applications/")
        check("applications show progress", dc.locator("main").get_by_text(re.compile("Interview", re.I)).count() > 0)
        dc.context.close()

        step("Admin")
        ap = new_page("admin")
        ap.goto(base + "/login/")
        ap.locator("form[action='/demo/admin/'] button").first.click()
        ap.wait_for_url(re.compile(r"/ops/$"))
        check("ops overview KPIs", ap.locator("[data-count]").count() >= 4)
        check("applications-by-status chart", ap.locator(".hbar").count() >= 5)
        check("best-match histogram", ap.locator(".cols .bar").count() >= 5)
        ap.locator("details summary").filter(has_text="table view").first.click()
        check("chart table view opens", ap.locator("table.ff").first.is_visible())
        shot(ap, shots, "19-ops-dashboard")
        ap.goto(base + "/ops/users/?role=candidate")
        check("users filter", ap.locator("table.ff tbody tr").count() > 0)
        row = ap.locator("table.ff tbody tr").filter(has_text=cand_email)
        if row.count() == 0:
            ap.goto(base + "/ops/users/")
            row = ap.locator("table.ff tbody tr").filter(has_text=cand_email)
        row.get_by_role("button", name=re.compile("disable", re.I)).click()
        ap.wait_for_load_state()
        check("disable a user", ap.locator("table.ff tbody tr").filter(has_text=cand_email).get_by_text("disabled").count() > 0)
        ap.locator("table.ff tbody tr").filter(has_text=cand_email).get_by_role("button", name=re.compile("enable", re.I)).click()
        ap.wait_for_load_state()
        check("re-enable the user", ap.locator("table.ff tbody tr").filter(has_text=cand_email).get_by_text("active").count() > 0)
        shot(ap, shots, "20-ops-users")
        ap.goto(base + "/ops/jobs/?q=IFRS")
        check("jobs search", ap.locator("table.ff tbody tr").count() >= 1)
        ap.goto(base + "/ops/jobs/?state=closed")
        check("jobs state filter", ap.locator("table.ff").count() == 1)
        ap.goto(base + "/ops/candidates/?q=Eve")
        ap.locator("table.ff tbody a").first.click()
        ap.wait_for_url(re.compile(r"/ops/candidates/\d+/"))
        check("CV detail for admin", "Django" in ap.inner_text("main"))
        ap.goto(base + "/admin/")
        check("Django admin opens", "Site administration" in ap.content() or "administration" in ap.content().lower())
        ap.goto(base + "/admin/matching/job/")
        check("Django admin job list", ap.locator("#result_list").count() == 1)
        ap.goto(base + "/hire/")
        check("admin can view recruiter side", ap.url.endswith("/hire/"))
        ap.goto(base + "/ops/")
        check("no horizontal scroll on ops overview", no_h_scroll(ap))
        ap.context.close()

        browser.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8011")
    ap.add_argument("--shots", default="")
    ap.add_argument("--headed", action="store_true")
    a = ap.parse_args()
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
    t0 = time.time()
    try:
        run(a.base.rstrip("/"), a.shots, a.headed)
    except Exception:
        traceback.print_exc()
        results.append(("script ran to the end", False, "exception above"))
    passed = sum(ok for _, ok, _ in results)
    print(f"\n{passed}/{len(results)} checks passed in {time.time() - t0:.0f}s")
    if problems:
        print(f"\n{len(problems)} browser problems (JS errors / failed requests):")
        for p in problems:
            print("  ", *p)
    else:
        print("No JavaScript errors or failed requests.")
    sys.exit(0 if passed == len(results) and not problems else 1)


if __name__ == "__main__":
    main()
