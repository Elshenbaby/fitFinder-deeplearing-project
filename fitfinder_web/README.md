# FitFinder web prototype (Django)

A local demo of **FitFinder**, the semantic CV-to-job matcher from the notebook
(`../FitFinder - CV to Job Matching.ipynb`), built as a small two-sided job platform:

- **Recruiters** post jobs, get the whole CV pool ranked for each job, invite people and move them through a
  pipeline (applied → shortlisted → interview → offer / not selected).
- **Candidates** upload a CV (PDF or text), see the open jobs ranked for them, apply, and track their applications.
- **Admins** see the platform: users, jobs, CVs, the loaded model, match quality and talent supply per category.

Every result shows its **fit score (cosine similarity, shown as is)** and the **matched / missing skills** that
explain it. The look (near-black and cream, oversized type, dashed rules, mono captions) is inspired by
oryzo.ai's design language; all content and branding are FitFinder's own.

> Decision support only: a person makes the final hiring decision.

It runs fully on your laptop: CPU or Apple Silicon (MPS). No CUDA, no Postgres, no `.env` needed.

## How it works

| Step | What happens |
|---|---|
| Clean | Every text goes through the same `clean_text` as the notebook/`app.py`: HTML, e-mails, phone numbers and URLs removed, glued words split (`ReconciliationsFinancial` → `Reconciliations Financial`). |
| Embed | Text split into 180-word chunks (max 8); each chunk embedded by MiniLM into a normalised 384-number vector; vectors averaged and re-normalised. |
| Store | Each CV/job stores its vector as float32 bytes in SQLite, plus its skills from the fixed skills list. |
| Search | All CV (and job) vectors live in one in-memory numpy matrix. A search is one matrix product + `argsort`. Only a newly pasted text is embedded; the pool is never re-embedded per request. |
| Explain | Fit score = cosine similarity, shown as is (bar length = score × 100 %). Matched skills = job skills found in the CV; missing = job skills not found. Skills do not change the score. |

The model: the **fine-tuned** `fitfinder-minilm/` folder (M3) if it is in the project root, otherwise the
**pretrained** `sentence-transformers/all-MiniLM-L6-v2` (M2). The header and the dashboard always show which one is
loaded and on which device.

## Setup

Requires Python 3.11 or newer (tested with 3.12). Django 5 does **not** run on macOS's built-in `python3` (3.9), so
create the venv with `python3.12` / `python3.11` (check with `python3.12 --version`).
Run everything from this `fitfinder_web/` folder.

```bash
cd fitfinder_web
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt     # Django, sentence-transformers, torch (~140 MB), datasets, pypdf, ...

python manage.py migrate
python manage.py import_pool        # ~2.5k Kaggle CVs, ~1 min on Apple Silicon (add --limit 200 for a quick test)
python manage.py import_jobs        # optional: 351 unique job descriptions from resume-job-description-fit
python manage.py seed_demo          # demo accounts + ~140 fictional jobs + applications
python manage.py runserver          # or: python manage.py runserver 8010  if port 8000 is taken
```

Open <http://127.0.0.1:8000/> and use one of the demo buttons on the landing or sign-in page.

### Demo accounts (password `fitfinder-demo`)

| Side | Email | What's there |
|---|---|---|
| Recruiter | `recruiter@fitfinder.demo` | Nour Hassan, Cedarline Accounting: 12 open roles with pipelines |
| Candidate | `candidate@fitfinder.demo` | Omar Farouk, backend Python developer with a CV, 5 applications and an invite |
| Admin | `admin@fitfinder.demo` | Platform overview, users/jobs/CVs, Django admin |

All demo companies, people and jobs are fictional. Anyone can also sign up as a recruiter or a candidate. The first run downloads the model (~90 MB) and the two datasets from Hugging Face
into `~/.cache/huggingface`; after that the model loads from that cache in a few seconds and everything works offline
except the Tailwind/HTMX CDN scripts (the pages need internet for styling).

### If the project is in iCloud Drive (Desktop / Documents sync)

macOS may "optimise storage" by evicting files to iCloud. A venv has ~47,000 files; when some are evicted, Python
hangs on import while macOS downloads them back. Keep the venv out of iCloud: a folder whose name ends in `.nosync`
is never synced, and a symlink keeps the usual `.venv` name working:

```bash
python3.12 -m venv .venv.nosync
ln -s .venv.nosync .venv            # all commands above work unchanged
```

Also right-click the project folder in Finder → **Keep Downloaded**, so templates, the model folder and the
notebook are always on disk during a demo.

The demo admin can open <http://127.0.0.1:8000/admin/> to browse or edit CVs, jobs, applications and profiles
(edits are re-cleaned and re-embedded on save).

### Commands

| Command | What it does |
|---|---|
| `import_pool [--limit N] [--batch-size 128]` | Loads `Divyaamith/Kaggle-Resume` (`Resume_str`, `Category`), cleans, drops CVs of 200 characters or fewer (as the notebook does), embeds in batches with a progress bar, saves. `--limit N` imports a random sample of N (seed 42) so all categories appear. Re-running skips CVs already stored, so you can run `--limit 200` first and the full import later. |
| `import_jobs [--limit N]` | Loads `cnamuangtoun/resume-job-description-fit` (train + test), keeps the unique cleaned job descriptions (351), uses the first line as the title, embeds, saves. In this dataset the first line is often a company blurb rather than a job title; jobs you create yourself have a real title. |
| `seed_demo [--reset] [--per-category 5]` | Creates the three demo accounts, 18 fictional companies with their recruiters, ~140 jobs over all 24 CV categories (titles, location, type, level, salary), the demo candidate's CV, and applications drawn from each job's top matches in the pool. Safe to re-run; `--reset` deletes only demo rows (demo users, `source="demo"` jobs/CVs) and seeds again. Run it after `import_pool` so the pipelines have people in them. |
| `rebuild_embeddings [--only candidates\|jobs] [--stale]` | Re-embeds everything with the currently loaded model (use after swapping in the fine-tuned model). `--stale` only re-embeds items made by a different model. |

You can run the import commands while the server is running: the server notices the new rows and rebuilds its
in-memory index before the next search.

## Swapping in the fine-tuned model

1. Run the notebook in Colab. Its last section saves the folder `fitfinder-minilm`.
2. In Colab's file browser, right-click `fitfinder-minilm` → *Download* (or zip it first:
   `!zip -r fitfinder-minilm.zip fitfinder-minilm`) and unzip it into the **project root**, next to `app.py`:
   ```
   project/
     app.py
     FitFinder - CV to Job Matching.ipynb
     fitfinder-minilm/        <- here (config.json, model.safetensors, tokenizer files, ...)
     fitfinder_web/
   ```
3. Re-embed the stored CVs and jobs with the new model, then restart the server:
   ```bash
   python manage.py rebuild_embeddings
   python manage.py runserver
   ```
4. The header badge now says **fine-tuned model (M3)**. If some vectors still come from the old model, the dashboard
   shows a warning, because scores from two different models are not comparable.

Environment overrides (all optional): `FITFINDER_FT_DIR` (another fine-tuned folder),
`FITFINDER_MODEL` (another pretrained model), `FITFINDER_DEVICE=cpu|mps|cuda` (default: automatic).

## Pages

| URL | Who | Page |
|---|---|---|
| `/` | everyone | Landing: live embedding map of the pool, keyword-vs-meaning demo, how it works, try it (anonymous, nothing saved) |
| `/login/`, `/signup/` | everyone | Sign in (with demo buttons) / create a recruiter or candidate account |
| `/hire/` | recruiter | Dashboard: open roles, new applicants, best pool score per job, recent pipeline activity |
| `/hire/jobs/new/` | recruiter | Post a job, with a live preview of the skills found in the description |
| `/hire/jobs/<id>/` | recruiter | Job workspace. **Matches**: ranked pool (slider 5–50, category filter), score ring, “Why this match?”, invite. **Pipeline**: kanban by status. **Details**: the posting |
| `/hire/jobs/<id>/candidates/<cid>/` | recruiter | Full CV, fit for this job, rank in the pool, status and private note |
| `/hire/search/` | recruiter | Talent search: paste any description, rank the pool without saving |
| `/me/` | candidate | Best-fit jobs, invites, skills to add (from the top 20 jobs), applications |
| `/me/jobs/`, `/me/jobs/<id>/` | candidate | Job board sorted by fit or newest, filters; job page with fit and apply |
| `/me/applications/`, `/me/profile/` | candidate | Application progress; edit CV (re-embedded on save) |
| `/ops/` | admin | Overview: KPIs, model and stale vectors, applications by status, CVs per open job by category, best-match distribution |
| `/ops/users/`, `/ops/jobs/`, `/ops/candidates/` | admin | Tables with filters; enable/disable users, open/close jobs, read any CV |
| `/admin/` | admin | Django admin |

## Tests

The tests replace the model with a tiny fake one, so they run in a few seconds without torch or the internet:

```bash
python manage.py test matching portal
```

They cover `clean_text`, `extract_skills`, `chunk_text`, the shape and normalisation of embeddings (including the
chunk averaging), storage as float32 bytes, that search results are sorted by score, that the index refreshes when
a CV is added, that searches don't re-embed the pool, that closed jobs leave the job index, sign-up and sign-in per
role, role isolation (403/404 across sides), posting a job, invite and status changes, CV onboarding (text and PDF),
applying, the admin pages, `seed_demo` (idempotent, reset only touches demo rows), and that the copied text
functions are still identical to the ones in `../app.py`.

### Browser test (whole site, real Chrome)

`e2e/run_e2e.py` clicks through every page as a visitor, a new job seeker, a new recruiter, the demo accounts and the
admin (sign-up for both sides, CV upload, apply, post a job, invite, pipeline, notes, admin tables, mobile layout),
and fails on any JavaScript error or failed request. It creates data, so point it at a copy of the database:

```bash
pip install -r requirements-dev.txt
cp db.sqlite3 /tmp/e2e.sqlite3
FITFINDER_DB=/tmp/e2e.sqlite3 python manage.py runserver 8011      # in another terminal
python e2e/run_e2e.py --base http://127.0.0.1:8011 --shots /tmp/ff-shots
```

## Project layout

```
fitfinder_web/
  manage.py  requirements.txt  README.md
  config/                  settings.py, urls.py
  matching/
    text.py                clean_text, SKILLS, extract_skills, chunk_text (verbatim copy of app.py)
    engine.py              model singleton (fine-tuned or pretrained, cuda/mps/cpu), embed(), score()
    index.py               in-memory numpy matrix of embeddings; search = matrix product + argsort
    models.py              Candidate, Job, Application (embedding as float32 bytes, skills as JSON)
    services.py            clean + embed + save, rank candidates for a job, rank jobs for a CV, quick match
    signals.py             refresh the index when a CV/job is saved or deleted
    admin.py
    management/commands/   import_pool, import_jobs, rebuild_embeddings
    tests/
  portal/                  the web app: landing, auth, recruiter / candidate / admin sides
    models.py              Profile (role: recruiter, candidate, admin)
    auth.py                role_required, home page per role
    views/                 public.py, recruiter.py, candidate.py, ops.py
    demo.py  demo_data.py  demo accounts and the fictional job generator
    management/commands/   seed_demo
    templates/portal/      base, landing, auth, recruiter/, candidate/, ops/, partials/
    static/portal/         app.css (design tokens), app.js (reveal, counters, score rings, map)
```

Match results are computed live (they take milliseconds) instead of being stored, so they never go stale when a CV
is added or the model changes.

## Limitations

Same as the project: English, mostly US data; fit labels behind the fine-tuned model are partly subjective; the
model can inherit bias from past labels; the skills list is fixed and only explains, it doesn't score. This is a
local prototype (debug mode, development secret key, demo passwords): don't deploy it as is.

## Created by

[Mohamed Elshenbaby](https://www.linkedin.com/in/mohamed-el-shenbaby-433a06244/)
