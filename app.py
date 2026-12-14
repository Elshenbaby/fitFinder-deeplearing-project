"""FitFinder demo app: semantic CV-to-job matching.

Run after the notebook has saved the fine-tuned model folder `fitfinder-minilm` next to this file:
    pip install -r requirements.txt
    python app.py
If the folder is missing, the app falls back to the pretrained model (M2) and says so in the page header.
"""
import html
import os
import re
from pathlib import Path

import gradio as gr
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

HERE = Path(__file__).parent
FT_DIR = HERE / "fitfinder-minilm"
BASE_MODEL = os.environ.get("FITFINDER_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
LOCAL_DATA = os.environ.get("FITFINDER_LOCAL_DATA")
CHUNK_WORDS, MAX_CHUNKS = 180, 8

# ---------------------------------------------------------------- text cleaning (same as the notebook)
PROTECTED = ["JavaScript", "TypeScript", "PowerPoint", "PowerBI", "QuickBooks", "SharePoint", "LinkedIn", "GitHub",
             "GitLab", "PostgreSQL", "MySQL", "MongoDB", "NoSQL", "DevOps", "PyTorch", "TensorFlow", "NumPy",
             "WordPress", "PeopleSoft", "NetSuite", "SalesForce", "HubSpot", "OneDrive", "iOS", "macOS", "iPhone",
             "YouTube", "AutoCAD", "SolidWorks", "InDesign", "ServiceNow", "BigQuery", "VMware", "WebSphere",
             "PayPal", "eCommerce", "ReactJS", "NodeJS", "jQuery", "AngularJS", "PhD", "MBA", "SaaS"]
_prot = {w: f"⁣{i}⁣" for i, w in enumerate(PROTECTED)}
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
URL = re.compile(r"(https?://\S+|www\.\S+)")
PHONE = re.compile(r"(?<!\d)(\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)")
GLUE = re.compile(r"(?<=[a-z]{2})(?=[A-Z][a-z])")
GLUE_PUNCT = re.compile(r"(?<=[a-z][.:;,])(?=[A-Z])")


def clean_text(t):
    t = html.unescape(str(t)); t = re.sub(r"<[^>]+>", " ", t)
    t = EMAIL.sub(" [EMAIL] ", t); t = URL.sub(" [URL] ", t); t = PHONE.sub(" [PHONE] ", t)
    t = GLUE_PUNCT.sub(" ", t)
    for w, ph in _prot.items(): t = t.replace(w, ph)
    t = GLUE.sub(" ", t)
    for w, ph in _prot.items(): t = t.replace(ph, w)
    t = re.sub(r"[ \t ]+", " ", t); t = re.sub(r"\s*\n\s*", "\n", t)
    return t.strip()


SKILLS = sorted({s.strip().lower() for s in """
python;java;javascript;typescript;c++;c#;.net;sql;nosql;mysql;postgresql;oracle;mongodb;scala;golang;php;ruby;swift;
kotlin;html;css;react;angular;vue;node.js;django;flask;spring;rest api;api;graphql;microservices;git;linux;unix;bash;
aws;azure;gcp;docker;kubernetes;terraform;jenkins;ci/cd;devops;agile;scrum;jira;salesforce;sap;erp;crm;servicenow;
machine learning;deep learning;nlp;computer vision;data analysis;data science;statistics;tableau;power bi;excel;spark;
hadoop;airflow;etl;data warehouse;snowflake;pandas;tensorflow;pytorch;accounting;gaap;audit;budgeting;forecasting;
financial reporting;financial analysis;reconciliation;accounts payable;accounts receivable;payroll;tax;quickbooks;
general ledger;cpa;invoicing;cost accounting;recruiting;onboarding;employee relations;benefits;compensation;hris;
talent acquisition;training;sales;business development;marketing;digital marketing;seo;social media;customer service;
account management;negotiation;lead generation;b2b;e-commerce;branding;project management;program management;
product management;operations;supply chain;logistics;procurement;inventory;quality assurance;testing;six sigma;lean;
compliance;risk management;security;networking;communication;leadership;teamwork;problem solving;time management;
presentation;microsoft office;autocad;solidworks;manufacturing;engineering;nursing;patient care;teaching;curriculum;
photoshop;illustrator;design""".replace("\n", "").split(";")} - {""})
_SK = {s: re.compile(r"(?<![A-Za-z0-9+#.])" + re.escape(s) + r"(?![A-Za-z0-9+#])", re.I) for s in SKILLS}


def extract_skills(text):
    return {s for s, p in _SK.items() if p.search(text)}


# ---------------------------------------------------------------- model and data
if FT_DIR.exists():
    model, model_label = SentenceTransformer(str(FT_DIR)), "fine-tuned model (M3)"
else:
    model, model_label = SentenceTransformer(BASE_MODEL), "pretrained model (M2): fine-tuned folder not found"
model.max_seq_length = 256


def chunk_text(t):
    w = t.split()
    return [" ".join(w[i:i + CHUNK_WORDS]) for i in range(0, max(len(w), 1), CHUNK_WORDS)][:MAX_CHUNKS] or [""]


def embed(texts):
    flat, owner = [], []
    for i, t in enumerate(texts):
        cs = chunk_text(t); flat += cs; owner += [i] * len(cs)
    F = model.encode(flat, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    E = np.zeros((len(texts), F.shape[1]), dtype=np.float32); np.add.at(E, owner, F)
    return E / np.linalg.norm(E, axis=1, keepdims=True).clip(min=1e-9)


if LOCAL_DATA:
    raw_pool = pd.read_parquet(f"{LOCAL_DATA}/pool.parquet")
    raw_jobs = pd.concat([pd.read_parquet(f"{LOCAL_DATA}/train.parquet"), pd.read_parquet(f"{LOCAL_DATA}/test.parquet")])
else:
    from datasets import load_dataset
    raw_pool = load_dataset("Divyaamith/Kaggle-Resume")["train"].to_pandas()
    fit = load_dataset("cnamuangtoun/resume-job-description-fit")
    raw_jobs = pd.concat([fit["train"].to_pandas(), fit["test"].to_pandas()])

pool = pd.DataFrame({"category": raw_pool.Category.astype(str).str.strip(), "resume": raw_pool.Resume_str.map(clean_text)})
pool = pool[pool.resume.str.len() > 200].reset_index(drop=True)
jobs = pd.Series(raw_jobs.job_description_text.map(clean_text).unique())

cache = HERE / f"pool_vectors_{'ft' if FT_DIR.exists() else 'base'}.npy"
if cache.exists() and np.load(cache).shape[0] == len(pool):
    POOL_E = np.load(cache)
else:
    print(f"Embedding {len(pool):,} CVs once (cached afterwards)...")
    POOL_E = embed(pool.resume.tolist()); np.save(cache, POOL_E)
JOBS_E = embed(jobs.tolist())


# ---------------------------------------------------------------- search functions
def fmt(s): return ", ".join(sorted(s)) if s else "-"


def find_candidates(job_text, k=10):
    job_text = clean_text(job_text or "")
    if len(job_text) < 30:
        return pd.DataFrame({"message": ["Paste a longer job description."]})
    q = embed([job_text])[0]; s = POOL_E @ q; need = extract_skills(job_text)
    rows = []
    for r, i in enumerate(np.argsort(-s)[: int(k)]):
        have = extract_skills(pool.resume[i])
        rows.append({"rank": r + 1, "fit score": round(float(s[i]), 3), "category": pool.category[i],
                     "matched skills": fmt(need & have), "missing skills": fmt(need - have),
                     "CV preview": pool.resume[i][:160].replace("\n", " ") + "..."})
    return pd.DataFrame(rows)


def find_jobs(cv_text, k=5):
    cv_text = clean_text(cv_text or "")
    if len(cv_text) < 30:
        return pd.DataFrame({"message": ["Paste a longer CV."]})
    q = embed([cv_text])[0]; s = JOBS_E @ q; have = extract_skills(cv_text)
    rows = []
    for r, i in enumerate(np.argsort(-s)[: int(k)]):
        need = extract_skills(jobs[i])
        rows.append({"rank": r + 1, "fit score": round(float(s[i]), 3),
                     "job (start)": jobs[i][:160].replace("\n", " ") + "...",
                     "skills you have": fmt(need & have), "skills to add": fmt(need - have)})
    return pd.DataFrame(rows)


with gr.Blocks(title="FitFinder") as demo:
    gr.Markdown(f"# FitFinder\nSemantic CV-to-job matching · using the **{model_label}** · "
                f"{len(pool):,} CVs and {len(jobs)} job descriptions indexed")
    with gr.Tab("Find candidates"):
        jt = gr.Textbox(label="Job description", lines=8, value=jobs[0])
        k1 = gr.Slider(5, 20, value=10, step=1, label="How many candidates")
        out1 = gr.Dataframe(wrap=True)
        gr.Button("Rank CVs", variant="primary").click(find_candidates, [jt, k1], out1)
    with gr.Tab("Find jobs"):
        ct = gr.Textbox(label="CV text", lines=8, value=pool.resume[0])
        k2 = gr.Slider(3, 10, value=5, step=1, label="How many jobs")
        out2 = gr.Dataframe(wrap=True)
        gr.Button("Find jobs", variant="primary").click(find_jobs, [ct, k2], out2)

if __name__ == "__main__" and os.environ.get("FITFINDER_NO_LAUNCH") != "1":
    demo.launch(share=True)
