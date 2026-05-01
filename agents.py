"""
RecruitAI — agents.py  (production build)
"""
import json, re, io
from groq import Groq

# ── Groq call ─────────────────────────────────────────────
def groq_call(system, user, api_key, max_tokens=2000):
    client = Groq(api_key=api_key)
    r = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role":"system","content":system},{"role":"user","content":user}],
        max_tokens=max_tokens, temperature=0.3,
    )
    return r.choices[0].message.content

# ── Safe JSON parse ───────────────────────────────────────
def safe_json(raw):
    cleaned = re.sub(r"```json\s*|\s*```","",str(raw)).strip()
    try:
        return json.loads(cleaned)
    except Exception:
        m = re.search(r"\{[\s\S]*\}", cleaned)
        if m:
            try: return json.loads(m.group())
            except Exception: pass
    return {}

# ── Clean AI text output ──────────────────────────────────
def clean_text(raw):
    """Handle dict, JSON string, or plain markdown text."""
    if isinstance(raw, dict):
        raw = raw.get("optimized_jd", "") or str(raw)
    raw = str(raw)
    # Unwrap JSON if AI returned JSON string
    try:
        cleaned = re.sub(r"```json\s*|\s*```","",raw).strip()
        d = json.loads(cleaned)
        if isinstance(d, dict) and d.get("optimized_jd"):
            raw = str(d["optimized_jd"])
    except Exception:
        pass
    raw = re.sub(r"(?m)^#{1,6}\s*","",raw)
    raw = re.sub(r"\*\*(.*?)\*\*",r"\1",raw)
    raw = re.sub(r"\*(.*?)\*",r"\1",raw)
    raw = re.sub(r"(?m)^[-*]\s+","• ",raw)
    raw = re.sub(r"```.*?```","",raw,flags=re.DOTALL)
    raw = re.sub(r"`([^`]+)`",r"\1",raw)
    raw = raw.replace("\\n","\n")
    raw = re.sub(r"\n{3,}","\n\n",raw)
    return raw.strip()

# ── Competitor map ────────────────────────────────────────
COMPETITOR_MAP = {
    "Capital One":          {"tier1":["Capital One"],                  "tier2":["JPMorgan Chase","Citi","Wells Fargo","Bank of America","Ally Financial","Discover","Goldman Sachs"],   "tier3":["Stripe","PayPal","Chime","SoFi","Brex","Affirm"]},
    "JPMorgan Chase":       {"tier1":["JPMorgan Chase","J.P. Morgan"], "tier2":["Goldman Sachs","Citi","Bank of America","Wells Fargo","Morgan Stanley","Capital One"],                 "tier3":["Stripe","Fidelity","Vanguard","BlackRock"]},
    "Citi":                 {"tier1":["Citi","Citibank"],              "tier2":["JPMorgan","Bank of America","Wells Fargo","HSBC","Barclays","Capital One"],                             "tier3":["American Express","Discover","Synchrony"]},
    "Ally Financial":       {"tier1":["Ally Financial","Ally Bank"],   "tier2":["Capital One","Discover","Synchrony","SoFi"],                                                           "tier3":["Chime","Varo","Dave"]},
    "FIS Global":           {"tier1":["FIS","FIS Global"],             "tier2":["Fiserv","Jack Henry","NCR","Temenos","Finastra"],                                                      "tier3":["Stripe","Adyen","Marqeta"]},
    "Fidelity Investments": {"tier1":["Fidelity Investments"],         "tier2":["Vanguard","BlackRock","Charles Schwab","T. Rowe Price"],                                               "tier3":["Robinhood","Betterment","Wealthfront"]},
    "Goldman Sachs":        {"tier1":["Goldman Sachs"],                "tier2":["Morgan Stanley","JPMorgan","Citi","Bank of America","Barclays"],                                       "tier3":["Blackstone","KKR","Apollo"]},
    "American Express":     {"tier1":["American Express","Amex"],      "tier2":["Visa","Mastercard","Discover","Capital One","Citi"],                                                   "tier3":["Stripe","PayPal","Square"]},
    "Wells Fargo":          {"tier1":["Wells Fargo"],                  "tier2":["JPMorgan","Bank of America","Citi","US Bank","Capital One"],                                           "tier3":["Stripe","PayPal"]},
    "Google":               {"tier1":["Google","Alphabet","YouTube"],  "tier2":["Meta","Microsoft","Apple","Amazon","Netflix"],                                                         "tier3":["Salesforce","Snowflake","Databricks"]},
    "Meta":                 {"tier1":["Meta","Facebook","Instagram"],  "tier2":["Google","TikTok","Snap","Twitter","Pinterest"],                                                        "tier3":["Apple","Microsoft","Amazon"]},
    "Amazon":               {"tier1":["Amazon","AWS"],                 "tier2":["Microsoft","Google","Apple","Walmart","Shopify"],                                                      "tier3":["Salesforce","Oracle","IBM"]},
    "Microsoft":            {"tier1":["Microsoft","Azure","LinkedIn"], "tier2":["Google","Amazon","Apple","Oracle","Salesforce"],                                                       "tier3":["SAP","IBM","ServiceNow"]},
    "Salesforce":           {"tier1":["Salesforce","Slack","Tableau"], "tier2":["HubSpot","Microsoft Dynamics","Oracle CRM","SAP"],                                                    "tier3":["Workday","ServiceNow","Zendesk"]},
    "Snowflake":            {"tier1":["Snowflake"],                    "tier2":["Databricks","Google BigQuery","Amazon Redshift","Azure Synapse"],                                      "tier3":["Palantir","dbt Labs","Fivetran"]},
    "Databricks":           {"tier1":["Databricks"],                   "tier2":["Snowflake","Google BigQuery","Cloudera","Palantir"],                                                   "tier3":["Amazon EMR","Azure HDInsight","Dremio"]},
    "CVS Health":           {"tier1":["CVS Health","CVS","Aetna"],     "tier2":["Walgreens","UnitedHealth","Cigna","Humana","Anthem"],                                                  "tier3":["Johnson & Johnson","Abbott","McKesson"]},
    "UnitedHealth":         {"tier1":["UnitedHealth","Optum"],         "tier2":["CVS","Aetna","Cigna","Humana","Anthem"],                                                               "tier3":["Epic Systems","Cerner"]},
    "Walmart":              {"tier1":["Walmart","Sam's Club"],         "tier2":["Target","Amazon","Costco","Kroger","Home Depot"],                                                      "tier3":["Shopify","Instacart","DoorDash"]},
    "Deloitte":             {"tier1":["Deloitte"],                     "tier2":["PwC","EY","KPMG","Accenture","IBM Consulting"],                                                        "tier3":["BCG","McKinsey","Capgemini","Infosys"]},
    "Accenture":            {"tier1":["Accenture"],                    "tier2":["Deloitte","IBM","Capgemini","Cognizant","Wipro","Infosys"],                                            "tier3":["TCS","HCL","Tech Mahindra"]},
    "AT&T":                 {"tier1":["AT&T"],                         "tier2":["Verizon","T-Mobile","Comcast","Charter"],                                                             "tier3":["Dish","Cox","Lumen"]},
    "Verizon":              {"tier1":["Verizon"],                      "tier2":["AT&T","T-Mobile","Comcast","Charter"],                                                                "tier3":["Dish","Cox","Frontier"]},
}

def get_competitor_ctx(client):
    if not client: return {}
    if client in COMPETITOR_MAP: return COMPETITOR_MAP[client]
    for k in COMPETITOR_MAP:
        if client.lower() in k.lower() or k.lower() in client.lower():
            return COMPETITOR_MAP[k]
    return {"tier1":[client],"tier2":[],"tier3":[]}

def domain_instruction(client):
    if not client: return ""
    ctx = get_competitor_ctx(client)
    t1 = ", ".join(ctx.get("tier1",[]))
    t2 = ", ".join(ctx.get("tier2",[])[:6])
    t3 = ", ".join(ctx.get("tier3",[])[:4])
    return (f"DOMAIN SCORING for {client}:\n"
            f"Tier 1 direct match → domain_score 85-99: {t1}\n"
            f"Tier 2 similar companies → domain_score 65-84: {t2}\n"
            f"Tier 3 adjacent → domain_score 45-64: {t3}\n"
            f"No match → domain_score 20-44: everything else.\n"
            f"Explain in domain_signals field.")

# ════════════════════════════════════════════════════════
# AGENT 1 — JD OPTIMIZER
# ════════════════════════════════════════════════════════
def run_jd_optimizer(jd_text, seniority, industry, api_key):
    system = (
        "You are an expert recruiter. Rewrite this job description.\n"
        "Return a JSON object with these exact keys — no markdown, no extra text:\n"
        '{"optimized_jd":"full clean rewritten JD text",'
        '"must_have_skills":["skill1","skill2"],'
        '"nice_to_have_skills":["skill1"],'
        '"keywords":["kw1","kw2"],'
        '"seniority_level":"Senior",'
        '"industry":"Financial Services",'
        '"role_taxonomy":"Data Engineering",'
        '"years_exp":"5+",'
        '"improvements":["improvement1","improvement2"]}'
    )
    user = f"Seniority: {seniority}. Industry: {industry}.\n\nJD:\n{jd_text}"
    raw = groq_call(system, user, api_key, max_tokens=3000)
    d = safe_json(raw)
    return {
        "optimized_jd":       clean_text(d.get("optimized_jd") or raw),
        "must_have_skills":   d.get("must_have_skills", []),
        "nice_to_have_skills":d.get("nice_to_have_skills", []),
        "keywords":           d.get("keywords", []),
        "seniority_level":    d.get("seniority_level", seniority),
        "industry":           d.get("industry", industry),
        "role_taxonomy":      d.get("role_taxonomy", "General"),
        "years_exp":          d.get("years_exp", "3+"),
        "improvements":       d.get("improvements", ["JD rewritten and optimized"]),
    }

# ════════════════════════════════════════════════════════
# AGENT 2+3 — SCORE ONE RESUME (called per-resume from app.py)
# ════════════════════════════════════════════════════════
def score_one_resume(resume_text, jd, client, api_key, index):
    dinstr = domain_instruction(client)
    system = (
        "You are an expert AI recruiter. Score ONE resume against the job description.\n"
        f"{dinstr}\n"
        "The candidate name is almost always the FIRST LINE of the resume.\n"
        "Return ONLY a JSON object — no markdown, no extra text:\n"
        '{"name":"first line of resume","current_title":"most recent title",'
        '"years_experience":"5","overall_score":80,"skills_score":85,'
        '"domain_score":75,"exp_score":80,"title_score":78,"recency_score":85,'
        '"strengths":["strength1","strength2","strength3"],'
        '"gaps":["gap1","gap2"],'
        '"why_matched":"one sentence",'
        '"matching_skills":["skill1","skill2"],'
        '"missing_skills":["skill1"],'
        '"domain_signals":"explain company background relevance",'
        '"risk_summary":"main risk or None"}'
    )
    user = f"JD:\n{jd[:700]}\n\nRESUME:\n{resume_text[:1800]}"
    try:
        raw = groq_call(system, user, api_key, max_tokens=900)
        d = safe_json(raw)
    except Exception:
        d = {}
    d.setdefault("name",           f"Candidate {index+1}")
    d.setdefault("current_title",  "Professional")
    d.setdefault("years_experience","?")
    d.setdefault("overall_score",  50)
    d.setdefault("skills_score",   50)
    d.setdefault("domain_score",   50)
    d.setdefault("exp_score",      50)
    d.setdefault("title_score",    50)
    d.setdefault("recency_score",  50)
    d.setdefault("strengths",      ["Resume reviewed"])
    d.setdefault("gaps",           [])
    d.setdefault("why_matched",    "Resume analyzed.")
    d.setdefault("matching_skills",[])
    d.setdefault("missing_skills", [])
    d.setdefault("domain_signals", "No domain filter applied.")
    d.setdefault("risk_summary",   "None identified.")
    return d

# ════════════════════════════════════════════════════════
# AGENT 5 — OUTREACH
# ════════════════════════════════════════════════════════
def run_outreach_generator(candidate_info, role, recruiter, company, tone, include_followup, api_key):
    fu = "Write followup_1 (Day 4) and followup_2 (Day 10) emails too." if include_followup else 'Set followup_1="" and followup_2="".'
    system = (
        f"You are a recruiter writing a personalized outreach email.\n"
        f"Tone: {tone}. Recruiter: {recruiter or 'the recruiting team'}. Company: {company or 'our firm'}.\n"
        f"{fu}\n"
        "Return ONLY JSON — no markdown:\n"
        '{"to":"first name","subject":"subject line","body":"full email",'
        '"followup_1":"day 4 email","followup_2":"day 10 email"}'
    )
    raw = groq_call(system, f"Role: {role}\nCandidate:\n{candidate_info}", api_key, max_tokens=1500)
    d = safe_json(raw)
    d.setdefault("to",        "Candidate")
    d.setdefault("subject",   f"Opportunity: {role}")
    d.setdefault("body",      clean_text(raw))
    d.setdefault("followup_1","")
    d.setdefault("followup_2","")
    return d

# ════════════════════════════════════════════════════════
# AGENT 6 — BOOLEAN BUILDER
# ════════════════════════════════════════════════════════
def run_boolean_builder(description, platform, bool_type, api_key):
    system = (
        "You are a talent sourcing expert. Generate boolean search strings.\n"
        "Return ONLY JSON:\n"
        '{"strings":[{"platform":"LinkedIn Recruiter","type":"Basic","query":"..."},'
        '{"platform":"LinkedIn Recruiter","type":"Advanced","query":"..."},'
        '{"platform":"Google X-Ray","type":"X-Ray","query":"..."},'
        '{"platform":"GitHub","type":"Code","query":"..."},'
        '{"platform":"LinkedIn Recruiter","type":"Diversity","query":"..."}],'
        '"sourcing_strategies":[{"strategy":"name","detail":"steps"},'
        '{"strategy":"name","detail":"steps"},{"strategy":"name","detail":"steps"},'
        '{"strategy":"name","detail":"steps"},{"strategy":"name","detail":"steps"}]}'
    )
    pnote = f"Focus on: {platform}" if platform != "All Platforms" else "All platforms"
    tnote = f"Type: {bool_type}" if bool_type != "All Types" else "All types"
    raw = groq_call(system, f"{pnote}. {tnote}.\nRole: {description}", api_key, max_tokens=2000)
    d = safe_json(raw)
    d.setdefault("strings", [])
    d.setdefault("sourcing_strategies", [])
    return d
