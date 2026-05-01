import os, re, io, datetime
import streamlit as st
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from agents import (
    run_jd_optimizer, score_one_resume, domain_instruction,
    run_outreach_generator, run_boolean_builder, COMPETITOR_MAP,
)

# ── PDF report ────────────────────────────────────────────
def make_pdf(c, jd=""):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter,
          rightMargin=.75*inch, leftMargin=.75*inch,
          topMargin=.75*inch,   bottomMargin=.75*inch)
    H  = ParagraphStyle("h",  fontSize=18,fontName="Helvetica-Bold",textColor=colors.HexColor("#1D6A4A"),spaceAfter=4)
    S  = ParagraphStyle("s",  fontSize=11,fontName="Helvetica",textColor=colors.HexColor("#666"),spaceAfter=14)
    B  = ParagraphStyle("b",  fontSize=10,fontName="Helvetica",textColor=colors.HexColor("#333"),spaceAfter=6,leading=15)
    LB = ParagraphStyle("lb", fontSize=9, fontName="Helvetica-Bold",textColor=colors.HexColor("#888"),spaceAfter=3,spaceBefore=10)
    FT = ParagraphStyle("ft", fontSize=8, fontName="Helvetica",textColor=colors.HexColor("#aaa"),alignment=TA_CENTER)
    sc = c.get("overall_score",0)
    story = [
        Paragraph("RecruitAI — Candidate Scorecard", H),
        HRFlowable(width="100%",thickness=2,color=colors.HexColor("#1D6A4A")),
        Spacer(1,10),
        Paragraph(c.get("name","Candidate"), ParagraphStyle("nm",fontSize=16,fontName="Helvetica-Bold")),
        Paragraph(f"{c.get('current_title','')}  |  {c.get('years_experience','?')} yrs  |  Score: {sc}%", S),
        Paragraph("SCORING BREAKDOWN", LB),
    ]
    tdata = [["Dimension","Score","Rating"]] + [
        [lbl, f"{c.get(k,0)}%", "Strong" if c.get(k,0)>=75 else "Moderate" if c.get(k,0)>=55 else "Weak"]
        for lbl,k in [("Skills Match","skills_score"),("Domain Fit","domain_score"),
                      ("Experience","exp_score"),("Title Fit","title_score"),("Recency","recency_score")]
    ]
    t = Table(tdata, colWidths=[3*inch,1.5*inch,1.5*inch])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#1D6A4A")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),10),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#F9FFFE"),colors.white]),
        ("GRID",(0,0),(-1,-1),.5,colors.HexColor("#ddd")),
        ("PADDING",(0,0),(-1,-1),6),
    ]))
    story.append(t); story.append(Spacer(1,12))
    for lbl, val in [
        ("MATCHED SKILLS",    ", ".join(c.get("matching_skills",[])  ) or "None"),
        ("MISSING SKILLS",    ", ".join(c.get("missing_skills",[])   ) or "All present"),
        ("WHY MATCHED",       c.get("why_matched","—")),
        ("DOMAIN SIGNAL",     c.get("domain_signals","—")),
        ("RISK SUMMARY",      c.get("risk_summary","None")),
    ]:
        story += [Paragraph(lbl, LB), Paragraph(val, B)]
    story += [
        Paragraph("STRENGTHS", LB),
        *[Paragraph(f"  • {s}", B) for s in c.get("strengths",[])],
        Paragraph("GAPS", LB),
        *([Paragraph(f"  • {g}", B) for g in c.get("gaps",[])] or [Paragraph("  None identified", B)]),
        Spacer(1,16),
        HRFlowable(width="100%",thickness=1,color=colors.HexColor("#eee")),
        Paragraph(f"RecruitAI  |  {datetime.datetime.now().strftime('%B %d, %Y')}  |  Confidential", FT),
    ]
    doc.build(story)
    return buf.getvalue()

# ── Page config ───────────────────────────────────────────
st.set_page_config(page_title="RecruitAI", page_icon="🎯", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'Plus Jakarta Sans',sans-serif}
.main{background:#F7F8FC}
.block-container{padding:1.5rem 2rem;max-width:1400px}
[data-testid="stSidebar"]{background:#1a1a2e!important}
[data-testid="stSidebar"] *{color:rgba(255,255,255,0.8)!important}
.mc{background:white;border-radius:12px;padding:18px 20px;border:1px solid #eee;box-shadow:0 2px 8px rgba(0,0,0,.05)}
.mn{font-size:30px;font-weight:800;color:#1D6A4A}
.ml{font-size:11px;color:#999;text-transform:uppercase;letter-spacing:.5px;font-weight:600}
.tm{background:#E8F5EE;color:#1D6A4A;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;margin:2px;display:inline-block;border:1px solid #b8ddc8}
.tg{background:#FDEDEC;color:#C0392B;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:600;margin:2px;display:inline-block;border:1px solid #f0c0ba}
.pb{margin:5px 0}
.pl{display:flex;justify-content:space-between;font-size:11px;color:#888;margin-bottom:3px}
.pt{height:6px;background:#f0f0f0;border-radius:3px;overflow:hidden}
.pf{height:100%;border-radius:3px}
.bb{background:#f0f9ff;border:1px solid #bae6fd;border-left:4px solid #0284c7;border-radius:8px;padding:14px;margin-bottom:10px}
.bl{font-size:10px;font-weight:700;text-transform:uppercase;color:#0284c7;margin-bottom:5px}
.bq{font-family:monospace;font-size:12px;color:#1e3a5f;word-break:break-all;line-height:1.7}
.stButton>button{border-radius:8px!important;font-weight:600!important}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────
for k,v in {"auth":False,"jd":None,"jd_raw":"","candidates":[],"emails":0}.items():
    if k not in st.session_state: st.session_state[k]=v

# ── Auth ──────────────────────────────────────────────────
def login():
    if st.session_state.auth: return True
    _,col,_ = st.columns([1,2,1])
    with col:
        st.markdown("<br><br>",unsafe_allow_html=True)
        st.markdown("""<div style='text-align:center;padding:40px;background:white;border-radius:16px;border:1px solid #eee;box-shadow:0 4px 24px rgba(0,0,0,.08)'>
        <div style='font-size:48px'>🎯</div>
        <h1 style='font-size:26px;font-weight:800;color:#1a1a2e;margin:8px 0 4px'>RecruitAI</h1>
        <p style='color:#888;font-size:13px;margin-bottom:24px'>AI-Powered Multi-Agent Recruiting Copilot</p>
        </div>""",unsafe_allow_html=True)
        st.markdown("<br>",unsafe_allow_html=True)
        pw = st.text_input("Team Password",type="password",placeholder="Enter team password")
        if st.button("🚀 Sign In",use_container_width=True,type="primary"):
            if pw == st.secrets.get("TEAM_PASSWORD", os.environ.get("TEAM_PASSWORD","recruitai2025")):
                st.session_state.auth=True; st.rerun()
            else: st.error("❌ Wrong password")
        st.caption("🔒 Internal access only")
    return False

if not login(): st.stop()

# ── API key ───────────────────────────────────────────────
API = st.secrets.get("GROQ_API_KEY", os.environ.get("GROQ_API_KEY",""))

# ── Sidebar ───────────────────────────────────────────────
with st.sidebar:
    st.markdown("<div style='padding:18px 10px 10px;text-align:center'><div style='font-size:26px'>🎯</div><h2 style='font-size:18px;font-weight:800;margin:4px 0 2px'>RecruitAI</h2><p style='font-size:9px;opacity:.4;text-transform:uppercase;letter-spacing:1px'>Multi-Agent Copilot</p></div>",unsafe_allow_html=True)
    st.divider()
    page = st.radio("",["🏠  Dashboard","✦  JD Optimizer","👥  Resume Ranking",
                         "📊  Scorecards","✉  Outreach Emails","🔍  Boolean Builder","⚡  Agent Console"],
                    label_visibility="collapsed")
    st.divider()
    st.markdown(f"<div style='font-size:11px;padding:2px 10px;opacity:.7'>{'🟢' if st.session_state.jd else '⚪'} JD Optimized</div>",unsafe_allow_html=True)
    st.markdown(f"<div style='font-size:11px;padding:2px 10px;opacity:.7'>{'🟢' if st.session_state.candidates else '⚪'} {len(st.session_state.candidates)} Candidates Ranked</div>",unsafe_allow_html=True)
    st.markdown(f"<div style='font-size:11px;padding:2px 10px;opacity:.7'>{'🟢' if st.session_state.emails else '⚪'} {st.session_state.emails} Emails Generated</div>",unsafe_allow_html=True)
    st.divider()
    if st.button("🚪 Sign Out",use_container_width=True):
        st.session_state.auth=False; st.rerun()

p = page.strip().split("  ")[-1]

# ════════════════════════════════════════════════════════
# DASHBOARD
# ════════════════════════════════════════════════════════
if p=="Dashboard":
    st.markdown("## 🎯 Welcome to RecruitAI")
    st.markdown("Your AI-powered multi-agent recruiting copilot — 6 agents working together.")
    st.markdown("<br>",unsafe_allow_html=True)
    c1,c2,c3,c4=st.columns(4)
    with c1: st.markdown(f"<div class='mc'><div class='mn'>{'✓' if st.session_state.jd else '—'}</div><div class='ml'>JD Optimized</div></div>",unsafe_allow_html=True)
    with c2: st.markdown(f"<div class='mc'><div class='mn'>{len(st.session_state.candidates)}</div><div class='ml'>Resumes Ranked</div></div>",unsafe_allow_html=True)
    short=len([c for c in st.session_state.candidates if c.get("overall_score",0)>=70])
    with c3: st.markdown(f"<div class='mc'><div class='mn'>{short}</div><div class='ml'>Shortlisted ≥70%</div></div>",unsafe_allow_html=True)
    with c4: st.markdown(f"<div class='mc'><div class='mn'>{st.session_state.emails}</div><div class='ml'>Emails Generated</div></div>",unsafe_allow_html=True)
    st.markdown("<br>",unsafe_allow_html=True)
    st.info("**How to use:** Start with **JD Optimizer** → paste your job description. Then go to **Resume Ranking** → paste all resumes separated by `***`. Scorecards, Outreach Emails, and Boolean Builder all auto-fill from your data.")

# ════════════════════════════════════════════════════════
# JD OPTIMIZER
# ════════════════════════════════════════════════════════
elif p=="JD Optimizer":
    st.markdown("## ✦ JD Optimization Agent")
    st.caption("Agent 1 — Rewrites your JD for clarity, inclusion, and sourcing effectiveness")
    col1,col2=st.columns([3,1])
    with col1:
        jd_in=st.text_area("Paste your Job Description *",height=220,placeholder="Paste any raw JD here...")
    with col2:
        sen=st.selectbox("Seniority",["Auto-detect","Entry Level","Mid Level","Senior","Staff / Principal","Director+"])
        ind=st.selectbox("Industry",["Auto-detect","Financial Services","Healthcare","Enterprise SaaS","AI / ML","E-Commerce","Cybersecurity","Government"])
        st.markdown("<br>",unsafe_allow_html=True)
        go=st.button("✦ Optimize JD",type="primary",use_container_width=True)

    if go:
        if not jd_in.strip(): st.error("Please paste a job description.")
        elif not API: st.error("GROQ_API_KEY not set in Hugging Face secrets.")
        else:
            with st.spinner("Agent 1 rewriting your JD..."):
                try:
                    r=run_jd_optimizer(jd_in,sen,ind,API)
                    st.session_state.jd=r
                    st.session_state.jd_raw=jd_in
                    st.success("✅ JD optimized successfully!")
                except Exception as e:
                    st.error(f"Error: {e}")

    if st.session_state.jd:
        r=st.session_state.jd
        st.divider()
        t1,t2,t3,t4=st.tabs(["📝 Optimized JD","🔄 Side-by-Side","🏷️ Skills & Keywords","🧠 Role Intelligence"])
        with t1:
            st.text_area("Optimized JD",value=r.get("optimized_jd",""),height=400,key="ojd")
            st.download_button("📋 Download",r.get("optimized_jd",""),file_name="optimized_jd.txt")
        with t2:
            a,b=st.columns(2)
            with a:
                st.markdown("**🔴 Original**")
                st.text_area("",value=st.session_state.jd_raw,height=380,key="orig")
            with b:
                st.markdown("**🟢 Optimized**")
                st.text_area("",value=r.get("optimized_jd",""),height=380,key="opt2")
        with t3:
            a,b=st.columns(2)
            with a:
                st.markdown("**✅ Must-Have Skills**")
                tags=" ".join([f"<span class='tm'>{s}</span>" for s in r.get("must_have_skills",[])])
                st.markdown(f"<div style='padding:12px;background:#f9fef9;border-radius:8px;border:1px solid #c8e6c9'>{tags or 'None detected'}</div>",unsafe_allow_html=True)
            with b:
                st.markdown("**💡 Nice-to-Have**")
                tags2=" ".join([f"<span class='tm' style='background:#fffde7;border-color:#fff176;color:#827717'>{s}</span>" for s in r.get("nice_to_have_skills",[])])
                st.markdown(f"<div style='padding:12px;background:#fffde7;border-radius:8px;border:1px solid #fff176'>{tags2 or 'None detected'}</div>",unsafe_allow_html=True)
            st.markdown("**🔑 Sourcing Keywords**")
            st.info("  |  ".join(r.get("keywords",[])) or "None extracted")
        with t4:
            a,b=st.columns(2)
            with a:
                st.markdown(f"**🎯 Seniority:** {r.get('seniority_level','—')}")
                st.markdown(f"**🏭 Industry:** {r.get('industry','—')}")
                st.markdown(f"**📚 Role Taxonomy:** {r.get('role_taxonomy','—')}")
                st.markdown(f"**⏱️ Experience:** {r.get('years_exp','—')} years")
            with b:
                st.markdown("**✅ Improvements Made**")
                for i in r.get("improvements",[]): st.markdown(f"- {i}")

# ════════════════════════════════════════════════════════
# RESUME RANKING
# ════════════════════════════════════════════════════════
elif p=="Resume Ranking":
    st.markdown("## 👥 Resume Screening & Ranking")
    st.caption("Agent 2+3 — Paste resumes separated by ***, score each one against the JD")
    st.info("📋 **How to add resumes:** Open each resume → Ctrl+A → Ctrl+C → paste below. Separate multiple resumes with `***` on its own line.")

    col1,col2=st.columns([3,2])
    with col1:
        rtxt=st.text_area("📝 Paste All Resumes Here (separate with ***)",height=300,
            placeholder="JANE DOE\nSenior Data Engineer | Capital One | 7 years\nSkills: Spark, Python, Databricks\n\n***\n\nJOHN SMITH\nData Engineer | JPMorgan | 4 years\nSkills: SQL, Python, AWS")
        if rtxt.strip():
            n=len([x for x in re.split(r"(?m)^\s*\*{3,}\s*$",rtxt) if x.strip() and len(x.strip())>50])
            if n: st.info(f"📊 {n} resume(s) detected")
    with col2:
        jd_pre=st.session_state.jd.get("optimized_jd","") if st.session_state.jd else ""
        jd_rank=st.text_area("Job Description *",value=jd_pre,height=150,placeholder="Auto-filled from JD Optimizer, or paste here.")
        cos=["(No filter)"] + sorted(COMPETITOR_MAP.keys())
        client=st.selectbox("🏢 Domain Filter (Agent 3)",cos)
        go=st.button("👥 Screen & Rank",type="primary",use_container_width=True)

    if go:
        if not jd_rank.strip(): st.error("Please paste a job description.")
        elif not rtxt.strip(): st.error("Please paste resume text.")
        elif not API: st.error("GROQ_API_KEY not set.")
        else:
            parts=[x.strip() for x in re.split(r"(?m)^\s*\*{3,}\s*$",rtxt) if x.strip() and len(x.strip())>50]
            parts=parts[:20]
            if not parts:
                st.error("Could not find resumes. Make sure to separate them with *** on its own line.")
            else:
                cv=client if not client.startswith("(No") else ""
                prog=st.progress(0)
                stat=st.empty()
                scored=[]
                for i,resume in enumerate(parts):
                    stat.text(f"⏳ Scoring {i+1} of {len(parts)}: {resume.split(chr(10))[0][:40]}...")
                    prog.progress((i+1)/len(parts))
                    scored.append(score_one_resume(resume,jd_rank,cv,API,i))
                scored.sort(key=lambda x:x.get("overall_score",0),reverse=True)
                st.session_state.candidates=scored
                stat.text(f"✅ Done! {len(scored)} candidates ranked.")
                st.success(f"✅ Top: {scored[0].get('name','—')} ({scored[0].get('overall_score',0)}%)")

    if st.session_state.candidates:
        cands=st.session_state.candidates
        st.divider()
        m1,m2,m3,m4=st.columns(4)
        m1.metric("Total",len(cands))
        m2.metric("Shortlisted ≥70%",len([c for c in cands if c.get("overall_score",0)>=70]))
        m3.metric("Top Score",f"{cands[0].get('overall_score',0)}%")
        m4.metric("Avg Score",f"{int(sum(c.get('overall_score',0) for c in cands)/len(cands))}%")

        sb=st.selectbox("Sort by",["Overall Score","Skills Match","Domain Fit","Experience"])
        sk={"Overall Score":"overall_score","Skills Match":"skills_score","Domain Fit":"domain_score","Experience":"exp_score"}[sb]
        cands=sorted(cands,key=lambda c:c.get(sk,0),reverse=True)

        st.markdown(f"### 🏆 Leaderboard — {len(cands)} candidates")
        for i,c in enumerate(cands):
            sc=c.get("overall_score",0)
            scls="score-hi" if sc>=80 else "score-mid" if sc>=60 else "score-lo"
            nm=c.get("name",f"Candidate {i+1}")
            with st.expander(f"#{i+1}  {nm}  —  {c.get('current_title','')}  —  {sc}%",expanded=(i==0)):
                h1,h2=st.columns([4,1])
                with h1:
                    st.markdown(f"**{nm}** · {c.get('current_title','')} · {c.get('years_experience','?')} yrs")
                    st.markdown(f"*{c.get('why_matched','')}*")
                with h2:
                    st.markdown(f"<div style='text-align:right'><span style='background:{'#E8F5EE' if sc>=80 else '#EBF5FB' if sc>=60 else '#FDEDEC'};color:{'#1D6A4A' if sc>=80 else '#1A5276' if sc>=60 else '#C0392B'};padding:4px 12px;border-radius:20px;font-weight:800'>{sc}%</span></div>",unsafe_allow_html=True)
                b1,b2,b3,b4=st.columns(4)
                for col,lbl,val,clr in[(b1,"Skills",c.get("skills_score",0),"#1D6A4A"),(b2,"Domain",c.get("domain_score",0),"#0F7B6C"),(b3,"Experience",c.get("exp_score",0),"#1A5276"),(b4,"Title Fit",c.get("title_score",0),"#B7950B")]:
                    with col:
                        st.markdown(f"<div class='pb'><div class='pl'><span>{lbl}</span><span><b>{val}%</b></span></div><div class='pt'><div class='pf' style='width:{val}%;background:{clr}'></div></div></div>",unsafe_allow_html=True)
                st.markdown("<br>",unsafe_allow_html=True)
                t1,t2=st.columns(2)
                with t1:
                    st.markdown("**✅ Matched Skills**")
                    st.markdown(" ".join([f"<span class='tm'>✓ {s}</span>" for s in c.get("matching_skills",[])[:8]]) or "None",unsafe_allow_html=True)
                with t2:
                    st.markdown("**❌ Missing Skills**")
                    st.markdown(" ".join([f"<span class='tg'>✗ {s}</span>" for s in c.get("missing_skills",[])[:6]]) or "✅ All present",unsafe_allow_html=True)
                st.markdown("<br>",unsafe_allow_html=True)
                g1,g2=st.columns(2)
                with g1:
                    st.markdown("**💪 Strengths**")
                    for s in c.get("strengths",[]): st.markdown(f"✅ {s}")
                with g2:
                    st.markdown("**⚠️ Gaps**")
                    gaps=c.get("gaps",[])
                    if gaps:
                        for g in gaps: st.markdown(f"⚠️ {g}")
                    else: st.markdown("✅ No significant gaps")
                if c.get("domain_signals"): st.info(f"🏢 {c['domain_signals']}")
                a1,a2=st.columns(2)
                with a1:
                    pdf=make_pdf(c)
                    st.download_button("📄 PDF Report",data=pdf,file_name=f"{nm.replace(' ','_')}.pdf",mime="application/pdf",key=f"pdf{i}")
                with a2:
                    st.caption(f"Risk: {c.get('risk_summary','None')}")

# ════════════════════════════════════════════════════════
# SCORECARDS
# ════════════════════════════════════════════════════════
elif p=="Scorecards":
    st.markdown("## 📊 Candidate Scorecards")
    st.caption("Full analysis for every ranked candidate")
    if not st.session_state.candidates:
        st.info("Run Resume Ranking first.")
    else:
        cands=st.session_state.candidates
        m1,m2,m3=st.columns(3)
        m1.metric("Total",len(cands))
        m2.metric("Shortlisted ≥70%",len([c for c in cands if c.get("overall_score",0)>=70]))
        m3.metric("Top Score",f"{cands[0].get('overall_score',0)}%")
        st.divider()
        for i,c in enumerate(cands):
            sc=c.get("overall_score",0)
            clr="#1D6A4A" if sc>=80 else "#1A5276" if sc>=60 else "#C0392B"
            nm=c.get("name",f"Candidate {i+1}")
            ini="".join(w[0] for w in nm.split()[:2] if w).upper()
            with st.expander(f"#{i+1} {nm} — {c.get('current_title','')} — {sc}%",expanded=(i==0)):
                st.markdown(f"""<div style='background:linear-gradient(135deg,{clr} 0%,{clr}cc 100%);border-radius:12px;padding:18px 22px;color:white;margin-bottom:14px;display:flex;align-items:center;gap:14px'>
                <div style='width:48px;height:48px;background:rgba(255,255,255,.2);border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:18px;font-weight:900;flex-shrink:0'>{ini}</div>
                <div style='flex:1'><div style='font-size:18px;font-weight:800'>{nm}</div>
                <div style='opacity:.85;font-size:12px'>{c.get("current_title","")} · {c.get("years_experience","?")} yrs</div>
                <div style='font-size:11px;opacity:.8;margin-top:3px'>{c.get("why_matched","")}</div></div>
                <div style='font-size:34px;font-weight:900;background:rgba(255,255,255,.15);padding:6px 14px;border-radius:8px'>{sc}%</div>
                </div>""",unsafe_allow_html=True)
                s1,s2=st.columns([3,2])
                with s1:
                    st.markdown("**📊 Scoring**")
                    for lbl,k,clr2 in[("Skills Match","skills_score","#1D6A4A"),("Domain Fit","domain_score","#0F7B6C"),("Experience","exp_score","#1A5276"),("Title Fit","title_score","#B7950B"),("Recency","recency_score","#7D3C98")]:
                        v=c.get(k,0)
                        st.markdown(f"<div class='pb' style='margin-bottom:7px'><div class='pl'><span style='font-weight:600'>{lbl}</span><span style='font-weight:800'>{v}%</span></div><div class='pt' style='height:7px'><div class='pf' style='width:{v}%;background:{clr2}'></div></div></div>",unsafe_allow_html=True)
                with s2:
                    st.markdown("**🌐 Domain Signal**")
                    st.info(c.get("domain_signals","No domain filter."))
                    rec="🟢 Strong recommend" if sc>=80 else "🟡 Worth a screen" if sc>=65 else "🔴 Below threshold"
                    st.markdown(f"**{rec}**")
                st.divider()
                g1,g2=st.columns(2)
                with g1:
                    st.markdown("**✅ Strengths**")
                    for s in c.get("strengths",[]): st.success(s)
                with g2:
                    st.markdown("**⚠️ Gaps**")
                    for g in c.get("gaps",[]): st.warning(g)
                    if not c.get("gaps"): st.success("No significant gaps")
                st.divider()
                sk1,sk2=st.columns(2)
                with sk1:
                    st.markdown("**🔧 Matched Skills**")
                    st.markdown(" ".join([f"<span class='tm'>✓ {s}</span>" for s in c.get("matching_skills",[])]) or "None",unsafe_allow_html=True)
                with sk2:
                    st.markdown("**❌ Missing**")
                    st.markdown(" ".join([f"<span class='tg'>✗ {s}</span>" for s in c.get("missing_skills",[])]) or "✅ All present",unsafe_allow_html=True)
                st.divider()
                pdf=make_pdf(c)
                st.download_button(f"📄 Download PDF — {nm}",data=pdf,file_name=f"{nm.replace(' ','_')}.pdf",mime="application/pdf",key=f"scpdf{i}",type="primary")

# ════════════════════════════════════════════════════════
# OUTREACH EMAILS
# ════════════════════════════════════════════════════════
elif p=="Outreach Emails":
    st.markdown("## ✉ Outreach Email Generator")
    st.caption("Agent 5 — Copy-paste personalized recruiter emails. Auto-filled from top ranked candidate.")
    top=st.session_state.candidates[0] if st.session_state.candidates else None
    pre=""
    if top:
        pre=(f"Name: {top.get('name','')}\nTitle: {top.get('current_title','')}\n"
             f"Experience: {top.get('years_experience','?')} years\n"
             f"Skills: {', '.join(top.get('matching_skills',[]))}\n"
             f"Strengths: {'; '.join(top.get('strengths',[]))}\n"
             f"Domain: {top.get('domain_signals','')}\n"
             f"Score: {top.get('overall_score','')}%")
        st.success(f"✅ Auto-filled from top candidate: **{top.get('name','')}** ({top.get('overall_score',0)}% match)")
    else:
        st.warning("Tip: Run Resume Ranking first to auto-fill candidate info.")

    jt=""
    if st.session_state.jd:
        lines=st.session_state.jd.get("optimized_jd","").split("\n")
        jt=next((l.strip() for l in lines if l.strip() and len(l.strip())>5),"")

    col1,col2=st.columns([3,2])
    with col1:
        ci=st.text_area("Candidate Info *",value=pre,height=180,placeholder="Name, title, skills, strengths...")
        role=st.text_input("Role Being Pitched *",value=jt,placeholder="e.g. Senior Data Engineer at Capital One")
    with col2:
        rname=st.text_input("Your Name",placeholder="Sarah Johnson")
        comp=st.text_input("Your Company",placeholder="TechRecruit Partners")
        tone=st.selectbox("Tone",["Professional & Direct","Warm & Conversational","Executive & Concise","Passive Candidate (Low Pressure)"])
        fu=st.checkbox("Include Day 4 & Day 10 follow-ups")
        go=st.button("✉ Generate Email",type="primary",use_container_width=True)

    if go:
        if not ci.strip() or not role.strip(): st.error("Fill in candidate info and role.")
        elif not API: st.error("GROQ_API_KEY not set.")
        else:
            with st.spinner("Agent 5 writing email..."):
                try:
                    r=run_outreach_generator(ci,role,rname,comp,tone,fu,API)
                    st.session_state.emails+=1
                    st.success("✅ Email ready! Copy and paste into Gmail or Outlook.")
                    st.markdown(f"""<div style='background:white;border:1.5px solid #e0e0e0;border-radius:12px;overflow:hidden;margin-bottom:12px'>
                    <div style='background:#f5f5f5;border-bottom:1px solid #e0e0e0;padding:10px 16px'>
                    <div style='font-size:11px;color:#999'>To: {r.get("to","")}</div>
                    <div style='font-size:15px;font-weight:700;color:#1a1a2e'>Subject: {r.get("subject","")}</div>
                    </div></div>""",unsafe_allow_html=True)
                    st.code(r.get("body",""),language=None)
                    st.caption("👆 Click the copy icon (top-right) to copy")
                    if fu and r.get("followup_1"):
                        st.markdown("**📅 Day 4 Follow-Up**")
                        st.code(r.get("followup_1",""),language=None)
                        st.markdown("**📅 Day 10 Follow-Up**")
                        st.code(r.get("followup_2",""),language=None)
                except Exception as e:
                    st.error(f"Error: {e}")

# ════════════════════════════════════════════════════════
# BOOLEAN BUILDER
# ════════════════════════════════════════════════════════
elif p=="Boolean Builder":
    st.markdown("## 🔍 Boolean & Sourcing Copilot")
    st.caption("Agent 6 — Search strings auto-filled from your JD keywords")
    bpre=""
    if st.session_state.jd:
        kw=st.session_state.jd.get("keywords",[])
        sn=st.session_state.jd.get("seniority_level","")
        ix=st.session_state.jd.get("industry","")
        rt=st.session_state.jd.get("role_taxonomy","")
        if kw: bpre=f"{rt} with {', '.join(kw[:10])}. {sn}. {ix} background preferred."
        if bpre: st.success("✅ Auto-filled from your JD keywords.")

    c1,c2=st.columns([3,1])
    with c1:
        bi=st.text_area("Role / Skills *",height=90,value=bpre,placeholder="Senior Data Engineer with Spark, Databricks, Python. Financial services background preferred.")
    with c2:
        plat=st.selectbox("Platform",["All Platforms","LinkedIn Recruiter","Google X-Ray","GitHub","Stack Overflow"])
        btype=st.selectbox("Type",["All Types","Basic Boolean","Advanced X-Ray","Diversity Sourcing","Passive Candidate"])
        go=st.button("🔍 Generate",type="primary",use_container_width=True)

    if go:
        if not bi.strip(): st.error("Describe the role first.")
        elif not API: st.error("GROQ_API_KEY not set.")
        else:
            with st.spinner("Agent 6 building strings..."):
                try:
                    r=run_boolean_builder(bi,plat,btype,API)
                    st.markdown("### 🔍 Boolean Search Strings")
                    for s in r.get("strings",[]):
                        st.markdown(f"<div class='bb'><div class='bl'>{s.get('platform','')} — {s.get('type','')}</div><div class='bq'>{s.get('query','')}</div></div>",unsafe_allow_html=True)
                        st.code(s.get("query",""),language=None)
                    st.divider()
                    st.markdown("### 🗺️ Sourcing Strategies")
                    for i,s in enumerate(r.get("sourcing_strategies",[]),1):
                        with st.expander(f"{i}. {s.get('strategy','')}"):
                            st.markdown(s.get("detail",""))
                except Exception as e:
                    st.error(f"Error: {e}")

# ════════════════════════════════════════════════════════
# AGENT CONSOLE
# ════════════════════════════════════════════════════════
elif p=="Agent Console":
    st.markdown("## ⚡ Agent Console")
    for badge,name,desc,bg in[
        ("Agent 1","JD Optimizer","Rewrites JD, extracts skills, maps seniority","#E8F5EE"),
        ("Agent 2","Resume Screener","Scores each resume individually — no token limit errors","#EBF5FB"),
        ("Agent 3","Domain Fit","Boosts scores for direct/similar/adjacent company experience","#FEF9E7"),
        ("Agent 4","Model Router","Uses Groq Llama 3.3 70B — free and fast","#F5EEF8"),
        ("Agent 5","Outreach","Personalized emails auto-filled from top candidate","#FEF9E7"),
        ("Agent 6","Boolean Copilot","Boolean strings auto-filled from JD keywords","#EBF5FB"),
    ]:
        st.markdown(f"<div style='background:{bg};border-radius:10px;padding:12px 16px;margin-bottom:8px;display:flex;align-items:center;gap:14px'><div style='min-width:60px;font-size:10px;font-weight:700;text-transform:uppercase;color:#555'>{badge}</div><div><div style='font-size:13px;font-weight:700;color:#1a1a2e'>{name}</div><div style='font-size:11px;color:#666'>{desc}</div></div><div style='margin-left:auto;font-size:11px;font-weight:600;color:#1D6A4A'>🟢 Active</div></div>",unsafe_allow_html=True)
    st.divider()
    c1,c2,c3=st.columns(3)
    c1.metric("JD Optimized","Yes" if st.session_state.jd else "No")
    c2.metric("Candidates Ranked",len(st.session_state.candidates))
    c3.metric("Emails Generated",st.session_state.emails)
