"""Fictional demo content for `manage.py seed_demo`.

Every company, person and job below is invented. Job descriptions are assembled
from per-category templates so they read like real postings and contain the kind
of vocabulary the Kaggle CVs use. That way the semantic matches you see while
testing are meaningful, not random.
"""
import random

# ---------------------------------------------------------------- companies
# (name, categories it hires for, one-line blurb)
COMPANIES = [
    ("Cedarline Accounting", ["ACCOUNTANT", "FINANCE", "BANKING", "HR", "INFORMATION-TECHNOLOGY"],
     "an independent advisory firm serving 400+ small and mid-sized businesses"),
    ("Kestrel Systems", ["INFORMATION-TECHNOLOGY", "ENGINEERING", "DIGITAL-MEDIA"],
     "a software company building tools for warehouses and delivery fleets"),
    ("Harbor & Pine Health", ["HEALTHCARE", "HR", "BPO"],
     "a network of outpatient clinics and diagnostic centres"),
    ("Brightloom Studio", ["DESIGNER", "DIGITAL-MEDIA", "ARTS"],
     "a brand and product studio working with consumer startups"),
    ("Orchard Lane Schools", ["TEACHER", "HR"],
     "a group of bilingual K-12 schools"),
    ("Tallgrass Farms Co-op", ["AGRICULTURE", "ENGINEERING", "SALES"],
     "a farming cooperative with grain, dairy and greenhouse farms"),
    ("Meridian Motors", ["AUTOMOBILE", "ENGINEERING", "SALES"],
     "a vehicle dealership and service group with 14 workshops"),
    ("Saltbridge Legal", ["ADVOCATE", "PUBLIC-RELATIONS"],
     "a commercial law firm advising on contracts, employment and disputes"),
    ("Copperleaf Kitchens", ["CHEF", "FITNESS"],
     "a restaurant group with three bistros and a central catering kitchen"),
    ("Skyward Aero Services", ["AVIATION", "ENGINEERING"],
     "an aircraft maintenance, repair and ground-handling provider"),
    ("Ironvale Construction", ["CONSTRUCTION", "ENGINEERING"],
     "a general contractor delivering commercial and residential projects"),
    ("Lumen Communications", ["PUBLIC-RELATIONS", "DIGITAL-MEDIA", "BUSINESS-DEVELOPMENT"],
     "a PR and communications agency for technology and healthcare brands"),
    ("Threadwell Apparel", ["APPAREL", "DESIGNER", "SALES"],
     "a clothing brand with its own production and 30 retail stores"),
    ("Pulse Fitness Club", ["FITNESS", "SALES"],
     "a chain of gyms and wellness studios"),
    ("Signal Desk", ["BPO", "SALES", "INFORMATION-TECHNOLOGY"],
     "a customer-support outsourcing company running multilingual contact centres"),
    ("Granite Peak Consulting", ["CONSULTANT", "BUSINESS-DEVELOPMENT", "FINANCE"],
     "a management consultancy helping companies grow"),
    ("Juniper Community Bank", ["BANKING", "FINANCE", "ACCOUNTANT"],
     "a regional retail and business bank"),
    ("Marigold Arts Collective", ["ARTS", "TEACHER", "PUBLIC-RELATIONS"],
     "a non-profit arts centre with galleries, workshops and a youth programme"),
]

LOCATIONS = ["Cairo", "Alexandria", "Dubai", "Riyadh", "London", "Berlin", "Amsterdam",
             "Toronto", "New York", "Remote"]

# Rough yearly base salary (USD) for a mid-level role in each category.
BASE_SALARY = {
    "ACCOUNTANT": 58, "ADVOCATE": 75, "AGRICULTURE": 45, "APPAREL": 44, "ARTS": 40, "AUTOMOBILE": 48,
    "AVIATION": 68, "BANKING": 62, "BPO": 34, "BUSINESS-DEVELOPMENT": 66, "CHEF": 40, "CONSTRUCTION": 60,
    "CONSULTANT": 78, "DESIGNER": 58, "DIGITAL-MEDIA": 52, "ENGINEERING": 72, "FINANCE": 70, "FITNESS": 36,
    "HEALTHCARE": 60, "HR": 55, "INFORMATION-TECHNOLOGY": 82, "PUBLIC-RELATIONS": 54, "SALES": 50, "TEACHER": 46,
}
LEVEL_MULT = {"entry": 0.7, "mid": 1.0, "senior": 1.35, "lead": 1.7}
LEVEL_WORD = {"entry": "Junior", "mid": "", "senior": "Senior", "lead": "Lead"}
LEVEL_YEARS = {"entry": "0-2 years", "mid": "2-5 years", "senior": "5+ years", "lead": "8+ years"}

# ---------------------------------------------------------------- role templates
# category -> {"titles": [...], "duties": [...], "needs": [...]}
ROLES = {
    "ACCOUNTANT": {
        "titles": ["Staff Accountant", "Accounts Payable Specialist", "Tax Accountant", "Audit Associate",
                   "Accounts Receivable Accountant", "Payroll Accountant"],
        "duties": ["Prepare monthly journal entries, accruals and balance sheet reconciliations.",
                   "Manage accounts payable and accounts receivable and chase overdue invoices.",
                   "Support the month-end and year-end close and prepare the general ledger for audit.",
                   "Prepare VAT and corporate tax returns and keep supporting schedules tidy.",
                   "Reconcile bank statements and investigate variances with clients.",
                   "Run payroll for client companies and file the related tax forms.",
                   "Build financial statements and management reports in Excel.",
                   "Work with auditors and answer audit queries with clear documentation."],
        "needs": ["Bachelor's degree in accounting or finance; CPA or ACCA in progress is a plus.",
                  "Solid knowledge of GAAP or IFRS and double-entry bookkeeping.",
                  "Hands-on experience with QuickBooks, SAP or a similar ERP.",
                  "Strong Excel skills: pivot tables, VLOOKUP and reconciliations.",
                  "Attention to detail and the ability to meet monthly deadlines.",
                  "Clear written communication with clients and colleagues."],
    },
    "FINANCE": {
        "titles": ["Financial Analyst", "FP&A Analyst", "Finance Manager", "Treasury Analyst", "Credit Analyst"],
        "duties": ["Build the annual budget and rolling forecasts with department heads.",
                   "Analyse variances between budget and actuals and explain the drivers.",
                   "Build financial models for pricing, investment and cash-flow decisions.",
                   "Prepare board and management reporting packs with clear KPIs.",
                   "Monitor cash position, liquidity and short-term funding needs.",
                   "Assess credit risk of customers and recommend credit limits."],
        "needs": ["Degree in finance, economics or accounting; CFA progress is a plus.",
                  "Advanced Excel and financial modelling skills.",
                  "Experience with forecasting, budgeting and variance analysis.",
                  "Familiarity with SQL or Power BI for reporting.",
                  "Ability to explain numbers to non-finance stakeholders."],
    },
    "BANKING": {
        "titles": ["Relationship Manager", "Branch Operations Officer", "Loan Officer", "Compliance Analyst",
                   "Personal Banker"],
        "duties": ["Manage a portfolio of retail and small-business customers and grow deposits.",
                   "Assess loan applications, analyse financial statements and structure credit proposals.",
                   "Ensure KYC and anti-money-laundering checks are completed on new accounts.",
                   "Handle branch operations, cash management and customer service escalations.",
                   "Cross-sell banking products including mortgages, cards and investments.",
                   "Monitor transactions and prepare compliance reports for regulators."],
        "needs": ["Degree in banking, finance or business.",
                  "Knowledge of credit analysis, KYC and AML regulations.",
                  "Strong customer service and sales skills.",
                  "Comfortable with core banking systems and Microsoft Office.",
                  "Integrity and careful handling of confidential information."],
    },
    "INFORMATION-TECHNOLOGY": {
        "titles": ["Backend Python Developer", "Django Developer", "Full-Stack Engineer", "DevOps Engineer",
                   "Data Engineer", "IT Support Engineer", "Machine Learning Engineer", "QA Automation Engineer",
                   "Systems Administrator", "Frontend Developer"],
        "duties": ["Design, build and maintain REST APIs in Python with Django or Flask.",
                   "Write clean, tested code and review pull requests from teammates.",
                   "Model data in PostgreSQL and write efficient SQL queries.",
                   "Containerise services with Docker and deploy them to AWS with CI/CD pipelines.",
                   "Build data pipelines that move and transform data for analytics.",
                   "Monitor production systems on Linux and respond to incidents.",
                   "Build responsive user interfaces with JavaScript, React and HTML/CSS.",
                   "Train and deploy machine learning models with Python, pandas and scikit-learn.",
                   "Automate tests with Selenium and pytest and keep the test suite fast.",
                   "Manage user accounts, networks, backups and Active Directory.",
                   "Provide hardware and software support to staff and document fixes."],
        "needs": ["Strong Python and experience with Django, Flask or FastAPI.",
                  "Good knowledge of SQL and relational databases such as PostgreSQL or MySQL.",
                  "Experience with Git, Docker and Linux.",
                  "Familiarity with AWS or Azure cloud services.",
                  "Experience with JavaScript and a modern frontend framework.",
                  "Understanding of testing, code review and agile delivery.",
                  "Experience with networking, Windows Server and troubleshooting.",
                  "Experience with machine learning, TensorFlow or PyTorch is a plus."],
    },
    "ENGINEERING": {
        "titles": ["Mechanical Engineer", "Electrical Engineer", "Project Engineer", "Maintenance Engineer",
                   "Process Engineer", "Quality Engineer"],
        "duties": ["Design mechanical components and assemblies in AutoCAD and SolidWorks.",
                   "Prepare technical drawings, specifications and bills of materials.",
                   "Plan preventive maintenance and troubleshoot equipment failures.",
                   "Lead root-cause analysis and continuous-improvement projects.",
                   "Coordinate with suppliers and contractors on project schedules.",
                   "Ensure compliance with safety standards and quality procedures such as ISO 9001."],
        "needs": ["Bachelor's degree in mechanical, electrical or industrial engineering.",
                  "Proficiency in AutoCAD, SolidWorks or MATLAB.",
                  "Experience with project management and scheduling.",
                  "Knowledge of lean manufacturing and Six Sigma is a plus.",
                  "Strong problem-solving and technical writing skills."],
    },
    "HR": {
        "titles": ["HR Generalist", "Talent Acquisition Specialist", "HR Business Partner", "Payroll and Benefits Coordinator",
                   "Learning and Development Specialist"],
        "duties": ["Manage the full recruitment cycle from job posting to offer.",
                   "Run onboarding and offboarding and keep employee records accurate.",
                   "Advise managers on employee relations, performance reviews and policies.",
                   "Coordinate payroll inputs, benefits enrolment and leave tracking.",
                   "Design training programmes and track learning outcomes.",
                   "Ensure compliance with labour law and maintain HR policies."],
        "needs": ["Degree in human resources, psychology or business administration.",
                  "Experience with an HRIS such as Workday or BambooHR.",
                  "Knowledge of employment law, recruitment and onboarding practices.",
                  "Excellent interpersonal and communication skills.",
                  "Discretion with confidential employee information."],
    },
    "HEALTHCARE": {
        "titles": ["Registered Nurse", "Medical Assistant", "Clinic Coordinator", "Patient Care Technician",
                   "Healthcare Administrator"],
        "duties": ["Provide direct patient care, take vital signs and administer medication.",
                   "Maintain accurate patient records in the electronic health record system.",
                   "Coordinate appointments, referrals and insurance pre-authorisations.",
                   "Educate patients and families on treatment plans and follow-up care.",
                   "Follow infection-control procedures and HIPAA privacy rules.",
                   "Support physicians during examinations and minor procedures."],
        "needs": ["Valid nursing licence or medical assistant certification.",
                  "BLS and CPR certification.",
                  "Experience with EHR systems such as Epic or Cerner.",
                  "Compassionate patient care and calm under pressure.",
                  "Knowledge of medical terminology and HIPAA."],
    },
    "DESIGNER": {
        "titles": ["Product Designer", "UI/UX Designer", "Graphic Designer", "Brand Designer", "Interior Designer"],
        "duties": ["Design user flows, wireframes and high-fidelity prototypes in Figma.",
                   "Run user research and usability tests and turn findings into design changes.",
                   "Create brand identities, typography systems and marketing materials.",
                   "Maintain a design system with reusable components.",
                   "Prepare print and digital artwork in Adobe Photoshop, Illustrator and InDesign.",
                   "Present concepts to clients and iterate on feedback."],
        "needs": ["Portfolio showing product, brand or interior design work.",
                  "Expert in Figma and the Adobe Creative Suite.",
                  "Understanding of typography, colour and layout.",
                  "Experience with user research and prototyping.",
                  "Strong communication and presentation skills."],
    },
    "DIGITAL-MEDIA": {
        "titles": ["Digital Marketing Specialist", "Social Media Manager", "Content Producer", "SEO Specialist",
                   "Video Editor"],
        "duties": ["Plan and run paid campaigns on Google Ads and social media platforms.",
                   "Create content calendars and publish posts across social channels.",
                   "Improve search rankings through SEO, keyword research and on-page fixes.",
                   "Shoot and edit video content with Adobe Premiere and After Effects.",
                   "Track campaign performance in Google Analytics and report on ROI.",
                   "Write copy for websites, newsletters and ads."],
        "needs": ["Experience with Google Analytics, Google Ads and Meta Ads Manager.",
                  "Strong copywriting and storytelling skills.",
                  "Knowledge of SEO and content marketing.",
                  "Video editing skills in Premiere Pro or Final Cut.",
                  "Data-driven approach to marketing."],
    },
    "TEACHER": {
        "titles": ["Mathematics Teacher", "English Teacher", "Science Teacher", "Primary School Teacher",
                   "Special Education Teacher"],
        "duties": ["Plan and deliver engaging lessons aligned with the curriculum.",
                   "Assess student progress and give clear, constructive feedback.",
                   "Differentiate instruction for students with different learning needs.",
                   "Manage the classroom and build a positive learning environment.",
                   "Communicate with parents through reports and meetings.",
                   "Contribute to extracurricular activities and school events."],
        "needs": ["Teaching certification and a degree in education or the subject area.",
                  "Experience with lesson planning and classroom management.",
                  "Familiarity with Google Classroom or another LMS.",
                  "Patience, creativity and strong communication skills.",
                  "Experience with IB or Cambridge curricula is a plus."],
    },
    "ADVOCATE": {
        "titles": ["Associate Lawyer", "Corporate Counsel", "Legal Advisor", "Litigation Associate", "Paralegal"],
        "duties": ["Draft and review commercial contracts, NDAs and service agreements.",
                   "Conduct legal research and prepare memos on case strategy.",
                   "Represent clients in court hearings and negotiations.",
                   "Advise on employment law, compliance and regulatory matters.",
                   "Manage case files, deadlines and filings.",
                   "Support due diligence on mergers and acquisitions."],
        "needs": ["Law degree and admission to the bar (paralegals: legal studies certificate).",
                  "Experience in contract drafting and litigation.",
                  "Strong legal research and writing skills.",
                  "Excellent negotiation and client communication.",
                  "Ability to manage several matters at once."],
    },
    "BUSINESS-DEVELOPMENT": {
        "titles": ["Business Development Manager", "Partnerships Manager", "Account Executive",
                   "Growth Manager", "Business Development Representative"],
        "duties": ["Identify new markets and build a pipeline of qualified leads.",
                   "Negotiate partnerships and close new business deals.",
                   "Prepare proposals, pitch decks and pricing.",
                   "Manage relationships with key accounts and grow revenue.",
                   "Track the pipeline in Salesforce or HubSpot and forecast revenue.",
                   "Research competitors and share market insights with leadership."],
        "needs": ["Track record of meeting revenue targets in B2B sales.",
                  "Experience with CRM tools such as Salesforce or HubSpot.",
                  "Strong negotiation and presentation skills.",
                  "Strategic thinking and market research skills.",
                  "Willingness to travel to meet clients."],
    },
    "SALES": {
        "titles": ["Sales Executive", "Retail Sales Associate", "Inside Sales Representative", "Sales Manager",
                   "Key Account Manager"],
        "duties": ["Meet monthly sales targets by prospecting and closing new customers.",
                   "Handle inbound leads and convert them into paying customers.",
                   "Build long-term relationships with key accounts.",
                   "Deliver product demos and handle objections.",
                   "Manage a sales team, set quotas and coach representatives.",
                   "Keep accurate records of deals and activity in the CRM."],
        "needs": ["Proven sales experience with measurable results.",
                  "Excellent communication, negotiation and customer service skills.",
                  "Experience with CRM software.",
                  "Self-motivated and target-driven.",
                  "Retail or B2B sales experience."],
    },
    "CONSULTANT": {
        "titles": ["Management Consultant", "Business Analyst", "Strategy Consultant", "ERP Consultant",
                   "Operations Consultant"],
        "duties": ["Analyse client operations and identify improvement opportunities.",
                   "Gather requirements, map processes and write business cases.",
                   "Build Excel models and PowerPoint presentations for executives.",
                   "Lead workshops with client stakeholders and manage change.",
                   "Implement and configure ERP modules such as SAP.",
                   "Manage project plans, risks and deliverables."],
        "needs": ["Degree in business, engineering or economics; MBA is a plus.",
                  "Strong analytical and problem-solving skills.",
                  "Advanced Excel and PowerPoint.",
                  "Experience in project management and stakeholder management.",
                  "Excellent communication and client-facing skills."],
    },
    "AGRICULTURE": {
        "titles": ["Farm Manager", "Agronomist", "Greenhouse Supervisor", "Agricultural Technician",
                   "Dairy Herd Manager"],
        "duties": ["Plan crop rotation, planting, irrigation and harvest schedules.",
                   "Monitor soil health, pests and diseases and recommend treatments.",
                   "Supervise farm workers and manage equipment maintenance.",
                   "Track yields, costs and inventory of seeds and fertiliser.",
                   "Ensure food safety and environmental compliance.",
                   "Manage animal health, feeding and breeding records."],
        "needs": ["Degree in agriculture, agronomy or animal science.",
                  "Hands-on farm management experience.",
                  "Knowledge of irrigation, crop protection and soil science.",
                  "Leadership and team supervision skills.",
                  "Comfortable working outdoors and with machinery."],
    },
    "AUTOMOBILE": {
        "titles": ["Automotive Technician", "Service Advisor", "Workshop Manager", "Diesel Mechanic",
                   "Automotive Parts Specialist"],
        "duties": ["Diagnose and repair engines, brakes, transmissions and electrical systems.",
                   "Perform scheduled maintenance and vehicle inspections.",
                   "Use diagnostic tools and scanners to find faults.",
                   "Explain repairs and estimates to customers.",
                   "Manage workshop scheduling, parts ordering and quality checks.",
                   "Keep service records accurate in the dealer management system."],
        "needs": ["Automotive technician certification (ASE or equivalent).",
                  "Experience with diagnostic equipment.",
                  "Knowledge of engine, brake and electrical systems.",
                  "Customer service skills.",
                  "Valid driver's licence."],
    },
    "CHEF": {
        "titles": ["Sous Chef", "Line Cook", "Head Chef", "Pastry Chef", "Catering Chef"],
        "duties": ["Prepare dishes to recipe standards during busy service.",
                   "Plan menus, cost dishes and control food waste.",
                   "Order stock, receive deliveries and manage inventory.",
                   "Train and supervise kitchen staff.",
                   "Maintain food safety and hygiene standards (HACCP).",
                   "Prepare large-batch catering for events."],
        "needs": ["Culinary diploma or equivalent kitchen experience.",
                  "Food safety certification.",
                  "Knowledge of menu planning and food costing.",
                  "Ability to work under pressure in a fast-paced kitchen.",
                  "Leadership and teamwork."],
    },
    "FITNESS": {
        "titles": ["Personal Trainer", "Group Fitness Instructor", "Fitness Manager", "Nutrition Coach",
                   "Strength and Conditioning Coach"],
        "duties": ["Design personalised training programmes for members.",
                   "Lead group classes such as HIIT, spin and yoga.",
                   "Assess fitness levels and track client progress.",
                   "Give nutrition and lifestyle guidance.",
                   "Sell personal training packages and memberships.",
                   "Keep the gym floor safe and equipment in order."],
        "needs": ["Personal trainer certification (ACE, NASM or equivalent).",
                  "CPR and first aid certification.",
                  "Knowledge of exercise science and nutrition.",
                  "Motivational communication skills.",
                  "Sales and customer service experience is a plus."],
    },
    "BPO": {
        "titles": ["Customer Support Agent", "Call Centre Team Leader", "Quality Analyst", "Technical Support Representative",
                   "Back Office Executive"],
        "duties": ["Handle inbound calls, chats and emails from customers.",
                   "Resolve billing and technical issues on the first contact.",
                   "Meet service-level targets for handle time and satisfaction.",
                   "Monitor calls and score them against quality standards.",
                   "Coach a team of agents and manage shift schedules.",
                   "Process back-office data entry and documentation."],
        "needs": ["Excellent spoken and written English; a second language is a plus.",
                  "Customer service experience in a call centre.",
                  "Comfortable with CRM and ticketing tools such as Zendesk.",
                  "Typing speed and accuracy.",
                  "Willingness to work rotating shifts."],
    },
    "CONSTRUCTION": {
        "titles": ["Site Engineer", "Construction Project Manager", "Quantity Surveyor", "Site Supervisor",
                   "Health and Safety Officer"],
        "duties": ["Supervise daily site activities and subcontractors.",
                   "Prepare cost estimates, bills of quantities and tenders.",
                   "Manage project schedules, budgets and progress reports.",
                   "Read drawings and make sure work follows specifications.",
                   "Enforce health and safety rules and run toolbox talks.",
                   "Coordinate inspections with clients and authorities."],
        "needs": ["Degree in civil engineering, construction management or quantity surveying.",
                  "Experience with AutoCAD and Primavera or MS Project.",
                  "Knowledge of building codes and site safety (OSHA).",
                  "Strong leadership on site.",
                  "Budget and contract management skills."],
    },
    "PUBLIC-RELATIONS": {
        "titles": ["PR Manager", "Communications Specialist", "Media Relations Officer", "Corporate Communications Lead",
                   "PR Account Executive"],
        "duties": ["Write press releases, media pitches and speeches.",
                   "Build relationships with journalists and secure coverage.",
                   "Manage crisis communications and reputation issues.",
                   "Plan events, launches and press conferences.",
                   "Run internal communications and newsletters.",
                   "Track media coverage and report on results."],
        "needs": ["Degree in communications, journalism or public relations.",
                  "Excellent writing and editing skills.",
                  "Media relations experience.",
                  "Event planning and social media skills.",
                  "Calm under pressure."],
    },
    "APPAREL": {
        "titles": ["Fashion Merchandiser", "Apparel Production Coordinator", "Textile Technologist",
                   "Store Manager", "Fashion Buyer"],
        "duties": ["Plan collections, assortments and buying budgets.",
                   "Coordinate production with factories and track samples.",
                   "Check fabric quality, fit and garment specifications.",
                   "Analyse sales data to plan stock and markdowns.",
                   "Manage a retail store team and visual merchandising.",
                   "Negotiate prices and delivery dates with suppliers."],
        "needs": ["Degree in fashion merchandising, textiles or business.",
                  "Knowledge of garment construction and fabrics.",
                  "Experience with retail sales and inventory.",
                  "Strong negotiation and Excel skills.",
                  "Eye for trends and visual merchandising."],
    },
    "ARTS": {
        "titles": ["Art Teacher", "Gallery Coordinator", "Illustrator", "Arts Programme Manager", "Museum Educator"],
        "duties": ["Plan and teach art workshops for children and adults.",
                   "Curate exhibitions and coordinate with artists.",
                   "Create illustrations for books, campaigns and products.",
                   "Write grant applications and manage programme budgets.",
                   "Lead gallery tours and education programmes.",
                   "Promote events through social media and community partners."],
        "needs": ["Degree in fine arts, art history or arts management.",
                  "Strong portfolio or curatorial experience.",
                  "Experience teaching or leading workshops.",
                  "Grant writing and event planning skills.",
                  "Creativity and community engagement."],
    },
    "AVIATION": {
        "titles": ["Aircraft Maintenance Technician", "Flight Operations Officer", "Avionics Technician",
                   "Ground Operations Supervisor", "Aviation Safety Officer"],
        "duties": ["Inspect, maintain and repair aircraft according to maintenance manuals.",
                   "Troubleshoot avionics, navigation and electrical systems.",
                   "Plan flight schedules, crew rosters and dispatch.",
                   "Supervise ramp, baggage and turnaround operations.",
                   "Maintain safety management systems and investigate incidents.",
                   "Keep maintenance logs compliant with FAA or EASA regulations."],
        "needs": ["Aircraft maintenance licence (FAA A&P or EASA Part-66) or aviation degree.",
                  "Knowledge of FAA or EASA regulations.",
                  "Experience with aircraft systems and maintenance documentation.",
                  "Strong safety mindset.",
                  "Willingness to work shifts at the airport."],
    },
}

INTROS = [
    "{company} is {blurb}. We are hiring a {title} to join our {team} team in {location}.",
    "Join {company}, {blurb}. As our {title} in {location} you'll work closely with the {team} team.",
    "{company} ({blurb}) is looking for a {title}. This role sits in the {team} team and is based in {location}.",
]
TEAM = {
    "ACCOUNTANT": "finance", "FINANCE": "finance", "BANKING": "retail banking", "INFORMATION-TECHNOLOGY": "platform",
    "ENGINEERING": "technical", "HR": "people", "HEALTHCARE": "clinical", "DESIGNER": "studio",
    "DIGITAL-MEDIA": "content", "TEACHER": "academic", "ADVOCATE": "legal", "BUSINESS-DEVELOPMENT": "growth",
    "SALES": "commercial", "CONSULTANT": "advisory", "AGRICULTURE": "farm", "AUTOMOBILE": "service",
    "CHEF": "kitchen", "FITNESS": "coaching", "BPO": "customer support", "CONSTRUCTION": "projects",
    "PUBLIC-RELATIONS": "communications", "APPAREL": "merchandising", "ARTS": "programmes", "AVIATION": "airport",
}
OUTROS = [
    "We offer health insurance, a learning budget and flexible hours.",
    "You'll get a clear growth path, mentoring and 25 days of paid leave.",
    "You also get hybrid work, a yearly bonus and paid certifications.",
]


def _employment(rng, level):
    if level == "entry" and rng.random() < 0.25:
        return "internship"
    return rng.choices(["full-time", "part-time", "contract"], weights=[80, 8, 12])[0]


def make_job(rng, company, blurb, category, level=None, title=None, location=None):
    """Return a dict of Job fields (without embedding)."""
    role = ROLES[category]
    level = level or rng.choices(["entry", "mid", "senior", "lead"], weights=[25, 40, 25, 10])[0]
    base_title = title or rng.choice(role["titles"])
    full_title = f"{LEVEL_WORD[level]} {base_title}".strip()
    location = location or rng.choice(LOCATIONS)
    duties = rng.sample(role["duties"], k=min(5, len(role["duties"])))
    needs = rng.sample(role["needs"], k=min(4, len(role["needs"])))
    intro = rng.choice(INTROS).format(company=company, blurb=blurb, title=full_title,
                                      team=TEAM[category], location=location)
    description = "\n".join([
        full_title, "", intro, "",
        "What you'll do:", *[f"- {d}" for d in duties], "",
        "What we're looking for:", f"- {LEVEL_YEARS[level]} of relevant experience.", *[f"- {n}" for n in needs], "",
        rng.choice(OUTROS),
    ])
    mid = BASE_SALARY[category] * LEVEL_MULT[level]
    lo = int(round(mid * rng.uniform(0.85, 0.95))) * 1000
    hi = int(round(mid * rng.uniform(1.1, 1.25))) * 1000
    emp = _employment(rng, level)
    if emp == "internship":
        lo, hi = 18000, 26000
    return {"title": full_title, "company": company, "category": category, "location": location,
            "employment_type": emp, "seniority": level, "salary_min": lo, "salary_max": hi,
            "description": description}


def generate_jobs(seed=42, per_category=5, owner_company="Cedarline Accounting", owner_jobs=12):
    """Generate fictional jobs.

    Returns (owner_jobs, other_jobs). `owner_jobs` belong to the demo recruiter's company;
    `other_jobs` is a list of (company, job_dict) for the other demo recruiters.
    """
    rng = random.Random(seed)
    by_cat = {}
    for name, cats, blurb in COMPANIES:
        for c in cats:
            by_cat.setdefault(c, []).append((name, blurb))

    # The demo recruiter: a realistic accounting-firm hiring mix.
    own_name, _, own_blurb = next(c for c in COMPANIES if c[0] == owner_company)
    own_plan = [("ACCOUNTANT", "mid", "Staff Accountant"), ("ACCOUNTANT", "entry", "Accounts Payable Specialist"),
                ("ACCOUNTANT", "senior", "Tax Accountant"), ("ACCOUNTANT", "mid", "Audit Associate"),
                ("ACCOUNTANT", "entry", "Payroll Accountant"), ("FINANCE", "mid", "Financial Analyst"),
                ("FINANCE", "senior", "FP&A Analyst"), ("FINANCE", "lead", "Finance Manager"),
                ("BANKING", "mid", "Compliance Analyst"), ("HR", "mid", "HR Generalist"),
                ("HR", "entry", "Talent Acquisition Specialist"),
                ("INFORMATION-TECHNOLOGY", "mid", "Backend Python Developer")]
    owner = [make_job(rng, own_name, own_blurb, c, lvl, t) for c, lvl, t in own_plan[:owner_jobs]]

    others = []
    for cat in sorted(ROLES):
        hirers = [h for h in by_cat.get(cat, []) if h[0] != owner_company] or by_cat[cat]
        n = per_category + (6 if cat == "INFORMATION-TECHNOLOGY" else 0)  # extra tech roles for the candidate demo
        titles = rng.sample(ROLES[cat]["titles"], k=len(ROLES[cat]["titles"]))
        for i in range(n):
            name, blurb = hirers[i % len(hirers)]
            others.append((name, make_job(rng, name, blurb, cat, title=titles[i % len(titles)])))
    return owner, others


# ---------------------------------------------------------------- demo people
OTHER_RECRUITERS = {
    # company -> (full name, email)
    "Kestrel Systems": ("Lina Mansour", "lina@kestrel.demo"),
    "Harbor & Pine Health": ("Daniel Okafor", "daniel@harborpine.demo"),
    "Brightloom Studio": ("Sara Lindqvist", "sara@brightloom.demo"),
    "Granite Peak Consulting": ("Youssef Adel", "youssef@granitepeak.demo"),
}
GENERIC_RECRUITER = ("Talent Team", "talent@{slug}.demo")

CANDIDATE_CV = """Omar Farouk
Backend Python Developer, Cairo, Egypt

Summary
Backend developer with 4 years of experience building web applications and REST APIs in Python.
I enjoy clean, well-tested code, simple architecture and working closely with product teams.

Experience
Backend Developer, Nilewave Commerce (2022 to present)
- Built and maintained REST APIs in Django and Django REST Framework for an online marketplace with 200k users.
- Designed PostgreSQL schemas and optimised slow SQL queries, cutting checkout latency by 40%.
- Containerised services with Docker and set up CI/CD pipelines with GitHub Actions; deployed to AWS (EC2, RDS, S3).
- Added background jobs with Celery and Redis for emails, invoices and reports.
- Wrote unit and integration tests with pytest; kept coverage above 85%.

Junior Python Developer, Deltaline Software (2020 to 2022)
- Developed internal tools in Flask and a small React dashboard for the operations team.
- Wrote data-processing scripts with pandas and scheduled ETL jobs.
- Worked in an agile team with code reviews, Git and Jira.

Education
BSc Computer Science, Cairo University, 2020

Skills
Python, Django, Flask, REST APIs, SQL, PostgreSQL, MySQL, Docker, AWS, Linux, Git, Celery, Redis,
pandas, JavaScript, React, HTML, CSS, pytest, agile, communication, teamwork.

Languages
Arabic (native), English (fluent)
"""
