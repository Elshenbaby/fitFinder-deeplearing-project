"""Shared text logic for FitFinder, copied verbatim from ../app.py (which matches the notebook).

clean_text, PROTECTED, the regexes, SKILLS, extract_skills and chunk_text are byte-for-byte copies so the web
prototype cleans, chunks and extracts skills exactly like the notebook and the Gradio demo.
tests/test_text.py checks that these definitions still match app.py.
"""
import html
import re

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


def chunk_text(t):
    w = t.split()
    return [" ".join(w[i:i + CHUNK_WORDS]) for i in range(0, max(len(w), 1), CHUNK_WORDS)][:MAX_CHUNKS] or [""]
