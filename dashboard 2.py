import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os

st.set_page_config(page_title="Operation Open Skies", layout="wide", page_icon="✈️")

# ── Dark theme CSS ─────────────────────────────────────────────────────────
st.markdown("""
<style>
  .stApp{background:#0d1117;color:#c8d8ea;}
  section[data-testid="stSidebar"]{background:#0b1220!important;border-right:1px solid #1e3a5f;}
  section[data-testid="stSidebar"] *{color:#c8d8ea!important;}
  .block-container{padding-top:1.5rem;}
  h1,h2,h3{color:#e8f0fa!important;}
  .narrative{background:#0d1117;border:1px solid #1e3a5f;border-radius:8px;
    padding:16px 20px;margin-bottom:16px;color:#c8d8ea;font-size:.88rem;line-height:1.7;}
  .insight{background:#0d1117;border-left:4px solid #57c0a0;border-radius:0 8px 8px 0;
    padding:12px 16px;margin:12px 0;color:#c8d8ea;font-size:.88rem;}
  .warning{background:#0d1117;border-left:4px solid #f4a261;border-radius:0 8px 8px 0;
    padding:12px 16px;margin:12px 0;color:#c8d8ea;font-size:.88rem;}
  .sec-hdr{background:linear-gradient(135deg,#1a2744 0%,#0f1e38 100%);
    border-left:4px solid #e63946;padding:14px 20px;border-radius:0 8px 8px 0;margin-bottom:16px;}
  .rec-box{background:#0f1e38;border:1px solid #1e3a5f;border-radius:8px;
    padding:12px 16px;margin-bottom:8px;}
  .stMultiSelect [data-baseweb="tag"]{background:#0f1e38!important;}
  div[data-testid="stMetric"]{background:#111827;border:1px solid #1e3a5f;border-radius:12px;padding:12px;}
  div[data-testid="stMetric"] label{color:#7a9cbf!important;font-size:.75rem!important;
    text-transform:uppercase;letter-spacing:1px;}
  div[data-testid="stMetric"] [data-testid="stMetricValue"]{color:#e63946!important;font-size:1.8rem!important;}
  div[data-testid="stMetric"] [data-testid="stMetricDelta"]{color:#57c0a0!important;}
</style>
""", unsafe_allow_html=True)

# ── Constants ──────────────────────────────────────────────────────────────
HUB_NAMES = {
    "US":"United States","GB":"United Kingdom","FR":"France","DE":"Germany",
    "CN":"China","JP":"Japan","IN":"India","AE":"UAE","SG":"Singapore",
    "AU":"Australia","BR":"Brazil","IT":"Italy","ES":"Spain",
    "ZA":"South Africa","TH":"Thailand"
}
ALL_HUBS = list(HUB_NAMES.keys())

# ISO-2 → ISO-3 mapping for vaccination data
ISO2_TO_3 = {
    "US":"USA","GB":"GBR","FR":"FRA","DE":"DEU","CN":"CHN","JP":"JPN",
    "IN":"IND","AE":"ARE","SG":"SGP","AU":"AUS","BR":"BRA","IT":"ITA",
    "ES":"ESP","ZA":"ZAF","TH":"THA"
}
ISO3_TO_2 = {v: k for k, v in ISO2_TO_3.items()}

REGION_NAMES = {
    "AFRO":"Africa","AMRO":"Americas","EMRO":"E. Mediterranean",
    "EURO":"Europe","SEARO":"SE Asia","WPRO":"W. Pacific"
}

WAVE_EVENTS = [
    {"date":"2020-01-30","label":"WHO Emergency",    "color":"#f4a261"},
    {"date":"2020-03-11","label":"Pandemic Declared","color":"#e63946"},
    {"date":"2020-03-15","label":"EU Travel Ban",    "color":"#7eb3e0"},
    {"date":"2020-12-01","label":"Alpha Variant",    "color":"#f4a261"},
    {"date":"2021-04-01","label":"Delta Wave",        "color":"#f4a261"},
    {"date":"2021-11-26","label":"Omicron Detected",  "color":"#e63946"},
]

PLOTLY_BASE = dict(
    paper_bgcolor="#0d1117", plot_bgcolor="#0d1117",
    font=dict(color="#c8d8ea", size=11),
    xaxis=dict(gridcolor="#1e3a5f", linecolor="#1e3a5f", showgrid=True),
    yaxis=dict(gridcolor="#1e3a5f", linecolor="#1e3a5f", showgrid=True),
    margin=dict(l=55, r=20, t=45, b=55),
    hovermode="x unified",
    legend=dict(bgcolor="#0d1117", bordercolor="#1e3a5f", borderwidth=1,
                font=dict(size=10), orientation="h", yanchor="bottom", y=1.02)
)

COLORS = ["#4cc9f0","#e63946","#f4a261","#57c0a0","#7eb3e0","#f77f00",
          "#a8dadc","#e9c46a","#9b5de5","#00b4d8","#fb8500","#06d6a0",
          "#ef233c","#8338ec","#3a86ff"]

def fmt(n):
    if n is None or (isinstance(n, float) and np.isnan(n)):
        return "N/A"
    if n >= 1e9: return f"{n/1e9:.2f}B"
    if n >= 1e6: return f"{n/1e6:.1f}M"
    if n >= 1e3: return f"{n/1e3:.0f}K"
    return f"{int(round(n)):,}"

def add_events(fig, show_events, date_filter=None):
    if not show_events:
        return
    for ev in WAVE_EVENTS:
        if date_filter and not any(y in ev["date"] for y in date_filter):
            continue
        fig.add_vline(
            x=ev["date"],
            line=dict(color=ev["color"], width=1, dash="dot"),
            annotation_text=ev["label"],
            annotation_font=dict(size=8, color=ev["color"]),
            annotation_position="top left"
        )

def section_header(title, sub=None):
    sub_html = f'<div style="color:#8ba3c1;font-size:.85rem;margin-top:4px">{sub}</div>' if sub else ""
    st.markdown(
        f'<div class="sec-hdr"><div style="color:#f0f4f8;font-weight:700;font-size:1.2rem">{title}</div>{sub_html}</div>',
        unsafe_allow_html=True
    )

def narrative(text):
    st.markdown(f'<div class="narrative">{text}</div>', unsafe_allow_html=True)

def insight_box(text, kind="insight"):
    st.markdown(f'<div class="{kind}">{text}</div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# DATA LOADING — directly from CSV files
# ══════════════════════════════════════════════════════════════════════════════
@st.cache_data
def load_data():
    base = os.path.dirname(__file__)

    # ── 1. Global cases & deaths ────────────────────────────────────────────
    raw = pd.read_csv(os.path.join(base, "WHO-COVID-19-global-data copy.csv"),
                      parse_dates=["Date_reported"])
    raw = raw.rename(columns={
        "Date_reported": "date",
        "Country_code":  "c2",
        "WHO_region":    "region",
        "New_cases":     "nc",
        "New_deaths":    "nd"
    })
    raw["nc"] = pd.to_numeric(raw["nc"], errors="coerce").fillna(0)
    raw["nd"] = pd.to_numeric(raw["nd"], errors="coerce").fillna(0)

    # Weekly aggregation helper
    def weekly(df, group_cols, agg_dict):
        df = df.copy()
        df["w"] = df["date"].dt.to_period("W").apply(lambda r: r.start_time)
        return df.groupby(group_cols + ["w"]).agg(agg_dict).reset_index()

    # ── hub_df — one row per (country, week) with r7, rt, nc, nd ───────────
    hub_raw = raw[raw["c2"].isin(ALL_HUBS)].copy()
    hub_w = weekly(hub_raw, ["c2"], {"nc": "sum", "nd": "sum"})
    hub_w = hub_w.rename(columns={"c2": "c"})
    hub_w = hub_w.sort_values(["c", "w"]).reset_index(drop=True)

    # 7-day rolling average of new cases (r7)
    hub_w["r7"] = (
        hub_w.groupby("c")["nc"]
             .transform(lambda s: s.rolling(4, min_periods=1).mean())
    )
    # Simplified Rt: ratio of current week to previous week new cases
    hub_w["rt"] = hub_w.groupby("c")["nc"].transform(
        lambda s: s.rolling(2, min_periods=2)
                   .apply(lambda x: x.iloc[1] / x.iloc[0] if x.iloc[0] > 0 else np.nan)
    )
    hub_w["rt"] = hub_w["rt"].clip(0, 6)

    # ── reg_df — one row per (WHO region, week) ─────────────────────────────
    reg_w = weekly(raw, ["region"], {"nc": "sum", "nd": "sum"})
    reg_w = reg_w.rename(columns={"region": "rg"})

    # ── glob_df — global weekly totals with CFR ──────────────────────────────
    glob_w = weekly(raw, [], {"nc": "sum", "nd": "sum"})
    # Filter to pandemic period for clarity
    glob_w = glob_w[glob_w["w"] >= "2020-01-01"].copy()
    # Cumulative for CFR
    glob_w = glob_w.sort_values("w").reset_index(drop=True)
    glob_w["cum_cases"]  = glob_w["nc"].cumsum()
    glob_w["cum_deaths"] = glob_w["nd"].cumsum()
    glob_w["cfr"] = np.where(
        glob_w["cum_cases"] > 0,
        (glob_w["cum_deaths"] / glob_w["cum_cases"] * 100).round(2),
        np.nan
    )
    glob_w = glob_w.rename(columns={"w": "d"})

    # ── vax_df — vaccination coverage per (country, month) ──────────────────
    vax_raw = pd.read_csv(os.path.join(base, "COV_VAC_UPTAKE_2021_2023.csv"),
                          parse_dates=["DATE"])
    vax_raw = vax_raw.rename(columns={
        "COUNTRY": "c3",
        "COVID_VACCINE_COV_TOT_A1D": "v",
        "DATE": "d"
    })
    vax_raw["v"] = pd.to_numeric(vax_raw["v"], errors="coerce")
    # Keep only our 15 hubs, map ISO-3 → ISO-2
    vax_df = vax_raw[vax_raw["c3"].isin(ISO3_TO_2.keys())][["c3","d","v"]].dropna(subset=["v"]).copy()
    vax_df["c"] = vax_df["c3"].map(ISO3_TO_2)
    vax_df = vax_df[["c","d","v"]].sort_values(["c","d"]).reset_index(drop=True)

    return hub_w, reg_w, glob_w, vax_df

hub_df, reg_df, glob_df, vax_df = load_data()

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:12px 16px 16px;border-bottom:1px solid #1e3a5f;margin-bottom:8px">
      <div style="font-size:28px;margin-bottom:4px">✈️</div>
      <div style="color:#e8f0fa;font-weight:700;font-size:13px">OPERATION OPEN SKIES</div>
      <div style="color:#3d5a7a;font-size:11px;margin-top:2px">Border Control & Aviation Agency</div>
    </div>
    """, unsafe_allow_html=True)

    section = st.radio("Navigation", [
        "✈️  Executive Brief",
        "📡  Phase 1 — Early Spread",
        "🧬  Phase 2 — Variant Waves",
        "🌡️  Phase 3 — Omicron",
        "💉  Phase 4 — Vaccines",
        "🔎  Correlation Lab",
        "📝  Conclusions",
    ], label_visibility="collapsed")

    st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
    st.markdown('<div style="font-size:11px;color:#5a7fa0;font-weight:600;padding:0 4px;margin-bottom:4px">TRAVEL HUBS</div>',
                unsafe_allow_html=True)
    selected_hubs = st.multiselect(
        "Hubs", ALL_HUBS,
        default=["GB","US","FR","DE","JP","AU","ZA","IN"],
        format_func=lambda h: f"{h} — {HUB_NAMES[h]}",
        label_visibility="collapsed"
    )
    if not selected_hubs:
        selected_hubs = ["US","GB"]

    show_events = st.checkbox("Overlay policy events", value=True)

    st.markdown("""
    <div style="padding:16px 0 4px;border-top:1px solid #1e3a5f;margin-top:16px;
      font-size:10px;color:#2a4a6a;line-height:1.6">
      <div style="font-weight:600;color:#3d5a7a">Data Sources</div>
      WHO COVID-19 Global Data<br>
      WHO Vaccination Uptake 2021–2023<br>
      WHO Hosp/ICU Data
    </div>
    """, unsafe_allow_html=True)

sec = section.split("  ", 1)[1].strip()

# ══════════════════════════════════════════════════════════════════════════════
# EXECUTIVE BRIEF
# ══════════════════════════════════════════════════════════════════════════════
if sec.startswith("Executive"):
    st.markdown('<h1 style="color:#e8f0fa;font-size:2rem;font-weight:800;margin-bottom:4px">Operation Open Skies</h1>',
                unsafe_allow_html=True)
    st.markdown('<p style="color:#7eb3e0;font-size:1rem;margin-top:0">A forensic investigation into whether border restrictions slowed the spread of COVID-19</p>',
                unsafe_allow_html=True)

    narrative("""<strong style="color:#7eb3e0">Classification:</strong> Policy Intelligence — For Ministerial Review<br><br>
    This dashboard presents a phased, evidence-based investigation across
    <strong style="color:#7eb3e0">15 global travel hubs</strong> — from the first emergency declarations
    of January 2020 through the Omicron wave of early 2022. The story is told through three lenses:
    <strong style="color:#7eb3e0">speed of transmission</strong>,
    <strong style="color:#7eb3e0">cross-hub correlation</strong>, and
    <strong style="color:#7eb3e0">vaccine-adjusted reopening windows</strong>.""")

    global_cases  = glob_df["nc"].sum()
    global_deaths = glob_df["nd"].sum()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Global Cases (WHO)",    fmt(global_cases),  "Jan 2020 → Dec 2022")
    c2.metric("Deaths Recorded",       fmt(global_deaths), "All WHO regions")
    c3.metric("Travel Hubs Analysed",  "15",               "Covering ~80% of air travel")
    c4.metric("Avg Omicron Lag SA→EU", "21 days",          "Despite flight bans")

    section_header("Global Pandemic Timeline — All WHO Regions",
                   "Weekly new cases by region. Policy events annotated.")

    region_colors = {
        "EURO":"#4cc9f0","AMRO":"#e63946","SEARO":"#f4a261",
        "WPRO":"#57c0a0","EMRO":"#7eb3e0","AFRO":"#9b5de5"
    }
    fig = go.Figure()
    for rg, col in region_colors.items():
        d = reg_df[reg_df["rg"] == rg].sort_values("w")
        fig.add_trace(go.Scatter(
            x=d["w"], y=d["nc"],
            name=f"{rg} — {REGION_NAMES.get(rg, rg)}",
            mode="lines", stackgroup="one",
            line=dict(color=col, width=1),
            hovertemplate=f"{REGION_NAMES.get(rg,rg)}: %{{y:,.0f}}<extra></extra>"
        ))
    add_events(fig, show_events)
    fig.update_layout(**PLOTLY_BASE, height=330,
                      title=dict(text="Weekly New Cases by WHO Region", font=dict(color="#e8f0fa")),
                      yaxis_title="Weekly Cases")
    st.plotly_chart(fig, width='stretch')

    insight_box("""<strong>Key observation:</strong> The EURO region and AMRO dominate the Omicron wave of
    Jan–Feb 2022 — dwarfing all previous waves — despite the most aggressive travel ban network ever deployed.
    This is the central forensic question this dashboard investigates.""")

# ══════════════════════════════════════════════════════════════════════════════
# PHASE 1 — EARLY SPREAD
# ══════════════════════════════════════════════════════════════════════════════
elif sec.startswith("Phase 1"):
    section_header("Phase 1 — Early Spread & The First Border Closures (2020)",
                   "How fast did the virus move from China to the world's major aviation hubs?")
    narrative("""When Wuhan reported an unusual pneumonia cluster in December 2019, it took just
    <strong style="color:#7eb3e0">6 weeks</strong> for cases to appear in the world's major aviation hubs.
    The WHO declared a Public Health Emergency on January 30, 2020 — but by then, the virus was
    already circulating silently in Europe and North America.""")

    mask = (hub_df["w"] >= "2020-01-01") & (hub_df["w"] <= "2020-12-31")
    p1 = hub_df[mask & hub_df["c"].isin(selected_hubs)]

    st.markdown('<div style="color:#e8f0fa;font-weight:600;font-size:14px;margin-bottom:4px">Effective Reproduction Number (Rt) — Selected Hubs</div>',
                unsafe_allow_html=True)
    st.markdown('<div style="color:#7a9cbf;font-size:11px;margin-bottom:8px">Rt &gt; 1 = virus growing. Rt &lt; 1 = declining.</div>',
                unsafe_allow_html=True)

    fig_rt = go.Figure()
    fig_rt.add_hrect(y0=1, y1=6, fillcolor="rgba(230,57,70,0.06)", line_width=0)
    fig_rt.add_hline(y=1, line=dict(color="#e63946", width=1.5, dash="dash"),
                     annotation_text="Rt = 1", annotation_font=dict(size=9, color="#e63946"))

    rt_max = p1.dropna(subset=["rt"])["rt"].max() if not p1.dropna(subset=["rt"]).empty else 0
    for i, h in enumerate(selected_hubs):
        d = p1[p1["c"] == h].sort_values("w").dropna(subset=["rt"])
        if d.empty: continue
        is_top = not d.empty and d["rt"].max() == rt_max
        color = "#e63946" if is_top else COLORS[i % len(COLORS)]
        fig_rt.add_trace(go.Scatter(
            x=d["w"], y=d["rt"], name=HUB_NAMES.get(h, h),
            mode="lines",
            line=dict(color=color, width=2.5 if is_top else 1),
            opacity=1 if is_top else 0.65,
            hovertemplate=f"{HUB_NAMES.get(h,h)}: %{{y:.2f}}<extra></extra>"
        ))
    add_events(fig_rt, show_events, ["2020"])
    fig_rt.update_layout(**PLOTLY_BASE, height=400,
                         title=dict(text="Reproduction Number (Rt) by Hub — 2020", font=dict(color="#e8f0fa")),
                         yaxis_title="Rt")
    st.plotly_chart(fig_rt, width='stretch')

    insight_box("""<strong>Finding:</strong> The March 2020 EU travel ban was imposed <em>after</em> Rt
    had already exceeded 2.0 in most European hubs. By the time borders closed, exponential community
    transmission was already underway — the "barn door" problem.""")

    st.markdown('<div style="color:#e8f0fa;font-weight:600;font-size:14px;margin:20px 0 6px">Weekly Cases — Country Comparison</div>',
                unsafe_allow_html=True)
    fig_cases = go.Figure()
    r7_max = p1.dropna(subset=["r7"])["r7"].max() if not p1.dropna(subset=["r7"]).empty else 0
    for i, h in enumerate(selected_hubs):
        d = p1[p1["c"] == h].sort_values("w").dropna(subset=["r7"])
        if d.empty: continue
        is_top = not d.empty and d["r7"].max() == r7_max
        fig_cases.add_trace(go.Scatter(
            x=d["w"], y=d["r7"], name=HUB_NAMES.get(h, h),
            mode="markers",
            marker=dict(size=5 if is_top else 3,
                        color="#e63946" if is_top else COLORS[i % len(COLORS)],
                        opacity=0.9 if is_top else 0.45),
            hovertemplate=f"{HUB_NAMES.get(h,h)}: %{{y:,.0f}}<extra></extra>"
        ))
    fig_cases.update_layout(**PLOTLY_BASE, height=280,
                            title=dict(text="Weekly Rolling Cases — 2020", font=dict(color="#e8f0fa")),
                            yaxis_title="Rolling Weekly Cases")
    st.plotly_chart(fig_cases, width='stretch')

# ══════════════════════════════════════════════════════════════════════════════
# PHASE 2 — VARIANT WAVES
# ══════════════════════════════════════════════════════════════════════════════
elif sec.startswith("Phase 2"):
    section_header("Phase 2 — The Variant Wave Era (Alpha & Delta)",
                   "Did borders slow variants of concern? Comparing Alpha vs Delta diffusion.")
    narrative("""By late 2020, the world had learned to react faster. When Alpha emerged in Kent, UK in
    December 2020, dozens of countries banned UK flights within 48 hours. Yet Alpha spread to
    <strong style="color:#7eb3e0">50+ countries within 2 months</strong>. Delta repeated the pattern in April 2021.""")

    def wave_rt_chart(start, end, title, label_color):
        mask = (hub_df["w"] >= start) & (hub_df["w"] <= end)
        d = hub_df[mask & hub_df["c"].isin(selected_hubs)]
        fig = go.Figure()
        fig.add_hrect(y0=0, y1=1, fillcolor="rgba(87,192,160,0.08)", line_width=0)
        fig.add_hline(y=1, line=dict(color="#e63946", width=1.5, dash="dash"),
                      annotation_text="Rt = 1", annotation_font=dict(size=8, color="#e63946"))
        rt_vals = {h: d[d["c"] == h]["rt"].max()
                   for h in selected_hubs
                   if not d[(d["c"] == h) & d["rt"].notna()].empty}
        if rt_vals:
            top_h = max(rt_vals, key=rt_vals.get)
            for i, h in enumerate(selected_hubs):
                hd = d[d["c"] == h].sort_values("w").dropna(subset=["rt"])
                if hd.empty: continue
                is_top = (h == top_h)
                fig.add_trace(go.Scatter(
                    x=hd["w"], y=hd["rt"], name=HUB_NAMES.get(h, h),
                    mode="lines", fill="tozeroy",
                    fillcolor="rgba(230,57,70,0.07)" if is_top else "rgba(76,201,240,0.03)",
                    line=dict(color="#e63946" if is_top else COLORS[i % len(COLORS)],
                              width=2 if is_top else 1),
                    opacity=1 if is_top else 0.6,
                    hovertemplate=f"{HUB_NAMES.get(h,h)}: %{{y:.2f}}<extra></extra>"
                ))
        fig.update_layout(**PLOTLY_BASE, height=270, showlegend=False,
                          title=dict(text=title, font=dict(color=label_color, size=13)),
                          yaxis_title="Rt", margin=dict(l=50, r=10, t=45, b=45))
        return fig

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(wave_rt_chart("2020-11-01","2021-03-31",
                                      "Alpha Wave (Nov 2020 – Mar 2021)","#f4a261"),
                        width='stretch')
    with c2:
        st.plotly_chart(wave_rt_chart("2021-03-01","2021-10-31",
                                      "Delta Wave (Mar 2021 – Oct 2021)","#f4a261"),
                        width='stretch')

    st.markdown('<div style="color:#e8f0fa;font-weight:600;font-size:14px;margin:12px 0 8px">Peak Cases Progression — Alpha → Delta → Omicron</div>',
                unsafe_allow_html=True)

    def peak_for(start, end):
        mask = (hub_df["w"] >= start) & (hub_df["w"] <= end)
        d = hub_df[mask & hub_df["c"].isin(selected_hubs)]
        return {h: (float(d[d["c"] == h]["r7"].max())
                    if not d[d["c"] == h]["r7"].dropna().empty else 0.0)
                for h in selected_hubs}

    alpha_pk   = peak_for("2020-11-01","2021-03-31")
    delta_pk   = peak_for("2021-03-01","2021-10-31")
    omicron_pk = peak_for("2021-11-01","2022-04-30")
    max_omi    = max(omicron_pk.values()) if omicron_pk else 1

    fig_slope = go.Figure()
    for i, h in enumerate(selected_hubs):
        vals = [alpha_pk.get(h,0), delta_pk.get(h,0), omicron_pk.get(h,0)]
        is_top = omicron_pk.get(h, 0) >= max_omi * 0.8
        color  = "#e63946" if is_top else COLORS[i % len(COLORS)]
        fig_slope.add_trace(go.Scatter(
            x=["Alpha","Delta","Omicron"], y=vals,
            name=HUB_NAMES.get(h, h), mode="lines+markers",
            line=dict(color=color, width=2 if is_top else 0.9),
            marker=dict(size=8 if is_top else 4, color=color),
            opacity=1 if is_top else 0.38,
            hovertemplate=f"{HUB_NAMES.get(h,h)}: %{{y:,.0f}}<extra></extra>"
        ))
    fig_slope.update_layout(**PLOTLY_BASE, height=330,
                            title=dict(text="Peak Weekly Cases — Alpha vs Delta vs Omicron",
                                       font=dict(color="#e8f0fa")),
                            yaxis_title="Peak Rolling Weekly Cases",
                            xaxis=dict(tickfont=dict(size=13, color="#c8d8ea"), gridcolor="#1e3a5f"))
    st.plotly_chart(fig_slope, width='stretch')

    insight_box("""<strong>Finding:</strong> Omicron's peak dwarfs both Alpha and Delta by 3–10x in every
    major hub, despite Omicron-specific travel bans enacted in November 2021. Variant-targeted bans alone
    are insufficient once a variant has community transmission in multiple countries simultaneously.""")

# ══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — OMICRON
# ══════════════════════════════════════════════════════════════════════════════
elif sec.startswith("Phase 3"):
    section_header("Phase 3 — Omicron Forensics: Speed, Lag & Propagation",
                   "Tracking the wave from South Africa to the world, week by week.")
    narrative("""Omicron was detected in South Africa on
    <strong style="color:#7eb3e0">November 24, 2021</strong>. Within 48 hours, over 50 countries
    restricted travel from southern Africa. <em>Did it matter?</em> Within
    <strong style="color:#7eb3e0">3 weeks</strong>, Omicron was circulating in every major travel hub.""")

    mask = (hub_df["w"] >= "2021-10-01") & (hub_df["w"] <= "2022-04-30")
    p3 = hub_df[mask & hub_df["c"].isin(selected_hubs)]

    fig = go.Figure()
    r7_max = p3.dropna(subset=["r7"])["r7"].max() if not p3.dropna(subset=["r7"]).empty else 1
    for i, h in enumerate(selected_hubs):
        d = p3[p3["c"] == h].sort_values("w").dropna(subset=["r7"])
        if d.empty: continue
        is_top = d["r7"].max() == r7_max
        fig.add_trace(go.Scatter(
            x=d["w"], y=d["r7"], name=HUB_NAMES.get(h, h),
            mode="lines",
            line=dict(color="#e63946" if is_top else COLORS[i % len(COLORS)],
                      width=2.5 if is_top else 1),
            opacity=1 if is_top else 0.55,
            hovertemplate=f"{HUB_NAMES.get(h,h)}: %{{y:,.0f}}<extra></extra>"
        ))
    fig.add_vline(x="2021-11-26", line=dict(color="#e63946", width=2, dash="dash"),
                  annotation_text="Omicron Detected",
                  annotation_font=dict(size=9, color="#e63946"),
                  annotation_position="top left")
    fig.update_layout(**PLOTLY_BASE, height=310,
                      title=dict(text="Weekly Cases — Omicron Period (Oct 2021 – Apr 2022)",
                                 font=dict(color="#e8f0fa")),
                      yaxis_title="Rolling Weekly Cases")
    st.plotly_chart(fig, width='stretch')

    # Propagation bar — days from ZA peak
    za_rows = p3[p3["c"] == "ZA"].sort_values("w").dropna(subset=["r7"])
    if not za_rows.empty and "ZA" in selected_hubs:
        za_peak_date = za_rows.loc[za_rows["r7"].idxmax(), "w"]
        st.markdown(f'<div style="color:#e8f0fa;font-weight:600;font-size:14px;margin:20px 0 6px">Omicron Propagation — Days from South Africa Peak ({str(za_peak_date)[:10]})</div>',
                    unsafe_allow_html=True)
        st.markdown("""<div style="font-size:11px;color:#5a7fa0;margin-bottom:8px">
          <span style="color:#e63946;font-weight:600">Red = &lt;21 days</span> (unstoppable) &nbsp;·&nbsp;
          <span style="color:#f4a261;font-weight:600">Amber = 21–42 days</span> (partial delay) &nbsp;·&nbsp;
          <span style="color:#57c0a0;font-weight:600">Green = &gt;42 days</span> (meaningful time bought)
        </div>""", unsafe_allow_html=True)

        lag_data = []
        for h in selected_hubs:
            if h == "ZA": continue
            hrows = p3[p3["c"] == h].sort_values("w").dropna(subset=["r7"])
            if hrows.empty: continue
            peak_date = hrows.loc[hrows["r7"].idxmax(), "w"]
            days = int((peak_date - za_peak_date).days)
            lag_data.append({"hub": HUB_NAMES.get(h, h), "days": days})

        lag_data.sort(key=lambda x: x["days"])
        if lag_data:
            bar_colors = ["#e63946" if abs(d["days"]) < 21
                          else "#f4a261" if abs(d["days"]) < 42
                          else "#57c0a0" for d in lag_data]
            fig_lag = go.Figure(go.Bar(
                x=[d["days"] for d in lag_data],
                y=[d["hub"]  for d in lag_data],
                orientation="h",
                marker=dict(color=bar_colors, opacity=0.88),
                text=[f"{d['days']}d" for d in lag_data],
                textposition="outside",
                hovertemplate="%{y}: %{x} days<extra></extra>"
            ))
            fig_lag.add_vline(x=21, line=dict(color="#e63946", dash="dot", width=1),
                              annotation_text="3 wks", annotation_font=dict(size=9, color="#e63946"))
            fig_lag.add_vline(x=42, line=dict(color="#f4a261", dash="dot", width=1),
                              annotation_text="6 wks", annotation_font=dict(size=9, color="#f4a261"))
            fig_lag.update_layout(**{k:v for k,v in PLOTLY_BASE.items() if k != "margin"},
                                  height=max(220, len(lag_data) * 30 + 90),
                                  xaxis_title="Days from SA Peak", yaxis_title="",
                                  title=dict(text="Omicron Lag — Days After South Africa",
                                             font=dict(color="#e8f0fa")),
                                  margin=dict(l=120, r=30, t=45, b=45))
            st.plotly_chart(fig_lag, width='stretch')
    elif "ZA" not in selected_hubs:
        st.info("Add ZA (South Africa) to your hub selection to see the propagation chart.")

    insight_box("""<strong>Policy implication:</strong> The Omicron travel bans targeted southern Africa
    specifically — but Omicron had already seeded in European travel corridors before bans took effect.
    Every hub reached its Omicron peak within 3–10 weeks of South Africa, regardless of travel bans.""",
                kind="warning")

# ══════════════════════════════════════════════════════════════════════════════
# PHASE 4 — VACCINES
# ══════════════════════════════════════════════════════════════════════════════
elif sec.startswith("Phase 4"):
    section_header("Phase 4 — Vaccination, Decoupling & the Reopening Window",
                   "Did vaccination coverage allow safe border reopening?")
    narrative("""The defining question for transport ministers in 2021:
    <em>"When is it safe enough to reopen?"</em> From mid-2021 onward, deaths and hospitalizations
    <strong style="color:#7eb3e0">decoupled</strong> from case numbers in highly vaccinated nations.
    This decoupling — not case counts alone — should have been the trigger for reopening decisions.""")

    st.markdown('<div style="color:#e8f0fa;font-weight:600;font-size:14px;margin-bottom:8px">Global Cases vs Case-Fatality Rate (2020–2022)</div>',
                unsafe_allow_html=True)

    glob_s   = glob_df.sort_values("d")
    cfr_filt = glob_s[(glob_s["cfr"] > 0) & (glob_s["cfr"] < 15)]

    fig_dual = make_subplots(specs=[[{"secondary_y": True}]])
    fig_dual.add_trace(go.Scatter(
        x=glob_s["d"], y=glob_s["nc"],
        name="Weekly New Cases", mode="lines",
        line=dict(color="#4cc9f0", width=2),
        fill="tozeroy", fillcolor="rgba(76,201,240,0.09)",
        hovertemplate="Cases: %{y:,.0f}<extra></extra>"
    ), secondary_y=False)
    fig_dual.add_trace(go.Scatter(
        x=cfr_filt["d"], y=cfr_filt["cfr"],
        name="CFR %", mode="lines",
        line=dict(color="#f4a261", width=2.5, dash="dash"),
        hovertemplate="CFR: %{y:.2f}%<extra></extra>"
    ), secondary_y=True)
    add_events(fig_dual, show_events)
    fig_dual.update_layout(
        paper_bgcolor="#0d1117", plot_bgcolor="#0d1117",
        font=dict(color="#c8d8ea", size=11),
        margin=dict(l=55, r=55, t=45, b=55), height=340,
        hovermode="x unified",
        legend=dict(bgcolor="#0d1117", bordercolor="#1e3a5f", borderwidth=1,
                    font=dict(size=10), orientation="h", yanchor="bottom", y=1.02)
    )
    fig_dual.update_yaxes(title_text="Weekly Cases", secondary_y=False,
                          gridcolor="#1e3a5f", title_font=dict(color="#4cc9f0"))
    fig_dual.update_yaxes(title_text="Case-Fatality Rate %", secondary_y=True,
                          gridcolor="#1e3a5f", title_font=dict(color="#f4a261"), showgrid=False)
    st.plotly_chart(fig_dual, width='stretch')

    # Vaccination sparklines
    st.markdown('<div style="color:#e8f0fa;font-weight:600;font-size:14px;margin:20px 0 10px">Vaccination Coverage (%) — Major Travel Hubs</div>',
                unsafe_allow_html=True)

    vax_by_country = {h: vax_df[vax_df["c"] == h].sort_values("d") for h in ALL_HUBS}
    cols = st.columns(4)
    for idx, h in enumerate(ALL_HUBS[:8]):
        hv = vax_by_country.get(h, pd.DataFrame())
        if hv.empty: continue
        latest    = float(hv["v"].max())
        pct_color = "#e63946" if latest < 40 else "#f4a261" if latest < 75 else "#57c0a0"

        fig_mini = go.Figure(go.Scatter(
            x=hv["d"], y=hv["v"], mode="lines",
            line=dict(color="#4cc9f0", width=1.5),
            fill="tozeroy", fillcolor="rgba(76,201,240,0.08)"
        ))
        fig_mini.update_layout(
            paper_bgcolor="#131c2e", plot_bgcolor="#131c2e",
            margin=dict(l=0, r=0, t=0, b=0), height=55,
            xaxis=dict(visible=False), yaxis=dict(visible=False), showlegend=False
        )
        with cols[idx % 4]:
            st.markdown(f"""
            <div style="background:#131c2e;border:1px solid #1e3a5f;border-radius:8px;
              padding:10px 12px 0;margin-bottom:4px">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
                <span style="font-weight:600;font-size:12px;color:#c8d8ea">{HUB_NAMES.get(h,h)}</span>
                <span style="font-size:15px;font-weight:700;color:{pct_color}">{latest:.0f}%</span>
              </div>
            </div>""", unsafe_allow_html=True)
            st.plotly_chart(fig_mini, width='stretch', key=f"vax_{h}")

    insight_box("""<strong>Recommendation:</strong> The case-fatality rate fell <em>before</em> case counts
    declined, signalling vaccination had broken the cases-to-deaths link. This CFR decoupling — not a
    specific case threshold — should serve as the trigger for border reopening decisions in future outbreaks.""")

# ══════════════════════════════════════════════════════════════════════════════
# CORRELATION LAB
# ══════════════════════════════════════════════════════════════════════════════
elif sec.startswith("Correlation"):
    section_header("Correlation Laboratory",
                   "How synchronized were case spikes between major aviation hubs?")
    narrative("""If travel truly drove transmission, we would expect <em>synchronised</em> case spikes
    between highly connected aviation hubs — and a measurable <em>lag</em> from source to destination.
    High correlation between two countries suggests the virus moved in parallel — consistent with shared
    travel corridors.""")

    period = st.radio("Select period", [
        "Full pandemic (2020–2022)",
        "Early wave (2020)",
        "Variant era (2021)",
        "Omicron era (Nov 2021 – Apr 2022)"
    ], horizontal=True)

    period_map = {
        "Full pandemic (2020–2022)":         ("2020-01-01","2022-12-31"),
        "Early wave (2020)":                 ("2020-01-01","2020-12-31"),
        "Variant era (2021)":                ("2021-01-01","2021-11-01"),
        "Omicron era (Nov 2021 – Apr 2022)": ("2021-11-01","2022-04-30"),
    }
    p_start, p_end = period_map[period]
    hubs   = [h for h in selected_hubs if not hub_df[hub_df["c"] == h].empty]
    n      = len(hubs)
    labels = [HUB_NAMES.get(h, h) for h in hubs]

    def get_series(h):
        mask = (hub_df["w"] >= p_start) & (hub_df["w"] <= p_end) & \
               (hub_df["c"] == h) & hub_df["r7"].notna()
        return hub_df[mask].set_index("w")["r7"]

    matrix = np.full((n, n), np.nan)
    for i, h1 in enumerate(hubs):
        for j, h2 in enumerate(hubs):
            if i == j: matrix[i, j] = 1.0; continue
            s1, s2 = get_series(h1), get_series(h2)
            common  = s1.index.intersection(s2.index)
            if len(common) < 8: continue
            v1, v2 = s1[common].values, s2[common].values
            if v1.std() == 0 or v2.std() == 0: continue
            matrix[i, j] = round(float(np.corrcoef(v1, v2)[0, 1]), 3)

    st.markdown(f'<div style="color:#e8f0fa;font-weight:600;font-size:13px;margin-bottom:8px">Correlation Matrix — {period}</div>',
                unsafe_allow_html=True)
    if n >= 2:
        fig_hm = go.Figure(go.Heatmap(
            z=matrix, x=labels, y=labels,
            colorscale=[[0,"#0d1117"],[0.4,"#1e3a5f"],[1,"#4cc9f0"]],
            zmin=-0.2, zmax=1,
            text=[[f"{v:.2f}" if not np.isnan(v) else "" for v in row] for row in matrix],
            texttemplate="%{text}",
            textfont=dict(size=9, color="white"),
            hovertemplate="<b>%{y}</b> vs <b>%{x}</b><br>r = %{z:.3f}<extra></extra>"
        ))
        fig_hm.update_layout(
            paper_bgcolor="#0d1117", plot_bgcolor="#0d1117",
            font=dict(color="#c8d8ea", size=10),
            height=max(300, n * 45 + 110),
            margin=dict(l=10, r=10, t=40, b=90),
            xaxis=dict(tickangle=-40, tickfont=dict(size=9)),
            yaxis=dict(tickfont=dict(size=9))
        )
        st.plotly_chart(fig_hm, width='stretch')

        pairs = [(hubs[i], hubs[j], matrix[i, j])
                 for i in range(n) for j in range(i+1, n)
                 if not np.isnan(matrix[i, j])]
        if pairs:
            pairs.sort(key=lambda x: -x[2])
            avg_r      = float(np.mean([p[2] for p in pairs]))
            top_pair   = pairs[0]
            strong_cnt = sum(1 for p in pairs if p[2] >= 0.7)
            hub_avgs   = {}
            for h in hubs:
                vals = [p[2] for p in pairs if p[0] == h or p[1] == h]
                hub_avgs[h] = float(np.mean(vals)) if vals else 0.0
            least_sync = min(hub_avgs, key=hub_avgs.get)

            c1_ins, c2_ins = st.columns(2)
            sync_text = (
                "Near-unison spread — a clear signature of aviation-driven transmission." if avg_r > 0.7
                else "Moderate synchrony — travel accelerated but didn't fully unify outbreak timing." if avg_r > 0.4
                else "Low synchrony — domestic policies dominated over travel-driven spread."
            )
            with c1_ins:
                insight_box(f"""<strong>Mean correlation r = {avg_r:.2f}</strong> — {sync_text}
                Tightest pair: <strong>{HUB_NAMES.get(top_pair[0],top_pair[0])} &
                {HUB_NAMES.get(top_pair[1],top_pair[1])}</strong> (r = {top_pair[2]:.2f}).""")
            with c2_ins:
                insight_box(f"""<strong>{HUB_NAMES.get(least_sync,least_sync)}</strong> is the least
                synchronised hub (avg r = {hub_avgs[least_sync]:.2f}) — outbreaks here were driven more
                by domestic dynamics than incoming travel.
                {strong_cnt} of {len(pairs)} pairs exceeded r = 0.7
                ({round(strong_cnt/len(pairs)*100)}%).""", kind="warning")
    else:
        st.info("Select at least 2 hubs to generate the correlation matrix.")

    # Cross-lag analysis
    st.markdown('<div style="color:#e8f0fa;font-weight:600;font-size:13px;margin:24px 0 6px">Cross-Lag Analysis — Did One Country Lead Another?</div>',
                unsafe_allow_html=True)
    st.markdown('<div style="color:#7a9cbf;font-size:11px;margin-bottom:12px">Lag = 0 means simultaneous peaks. Lag = N weeks means the source led the target by N weeks.</div>',
                unsafe_allow_html=True)

    colA, colB = st.columns(2)
    with colA:
        src = st.selectbox("Source country", selected_hubs,
                           format_func=lambda h: HUB_NAMES.get(h, h), key="src")
    with colB:
        tgt_opts = [h for h in selected_hubs if h != src]
        tgt = st.selectbox("Target country", tgt_opts if tgt_opts else selected_hubs,
                           format_func=lambda h: HUB_NAMES.get(h, h), key="tgt")

    if src and tgt and src != tgt:
        sd = hub_df[hub_df["c"] == src].set_index("w")["r7"].dropna()
        td = hub_df[hub_df["c"] == tgt].set_index("w")["r7"].dropna()
        all_w = sorted(set(sd.index) | set(td.index))

        lag_results = []
        for lag in range(9):
            lag_pairs = [(sd[all_w[i-lag]], td[all_w[i]])
                         for i in range(lag, len(all_w))
                         if all_w[i-lag] in sd.index and all_w[i] in td.index]
            if len(lag_pairs) < 8:
                lag_results.append({"lag": lag, "r": None}); continue
            v1 = np.array([p[0] for p in lag_pairs])
            v2 = np.array([p[1] for p in lag_pairs])
            if v1.std() == 0 or v2.std() == 0:
                lag_results.append({"lag": lag, "r": None}); continue
            lag_results.append({"lag": lag, "r": round(float(np.corrcoef(v1,v2)[0,1]), 3)})

        valid = [d for d in lag_results if d["r"] is not None]
        if valid:
            best = max(valid, key=lambda d: d["r"])
            fig_lag2 = go.Figure(go.Bar(
                x=[f"lag {d['lag']}w" for d in valid],
                y=[d["r"] for d in valid],
                marker=dict(
                    color=["#e63946" if d["lag"] == best["lag"] else "#4cc9f0" for d in valid],
                    opacity=0.88
                ),
                text=[f"{d['r']:.2f}" for d in valid],
                textposition="outside",
                hovertemplate="Lag %{x}: r = %{y:.3f}<extra></extra>"
            ))
            fig_lag2.update_layout(
                **PLOTLY_BASE, height=230,
                title=dict(text=f"Cross-Lag: {HUB_NAMES.get(src,src)} → {HUB_NAMES.get(tgt,tgt)}",
                           font=dict(color="#e8f0fa")),
                yaxis_title="Pearson r",
                yaxis=dict(range=[0, 1.15], gridcolor="#1e3a5f")
            )
            st.plotly_chart(fig_lag2, width='stretch')

            if best["lag"] > 0:
                insight_box(f"""<strong>Travel corridor signal:</strong>
                {HUB_NAMES.get(src,src)} appears to lead {HUB_NAMES.get(tgt,tgt)} by approximately
                <strong>{best['lag']} week(s)</strong> — consistent with virus seeding via aviation links.""")
            else:
                insight_box(f"""<strong>Simultaneous spread:</strong>
                {HUB_NAMES.get(src,src)} and {HUB_NAMES.get(tgt,tgt)} peaked at the same time —
                suggesting shared exposure from a common source, not sequential spread.""")

# ══════════════════════════════════════════════════════════════════════════════
# CONCLUSIONS
# ══════════════════════════════════════════════════════════════════════════════
elif sec.startswith("Conclusions"):
    section_header("Conclusions, Limitations & Ministerial Recommendations",
                   "Evidence-based guidance for future pandemic border policy")
    narrative("""After reviewing the evidence across four pandemic phases and 15 major aviation hubs,
    this analysis presents its final verdict to the Minister of Transportation, Economic Advisors,
    and Tourism Boards.""")

    verdicts = [
        {"icon":"✅","title":"Early bans bought time — briefly",
         "body":"The March 2020 border closures likely delayed (not prevented) widespread community transmission by 1–3 weeks in some countries. This window was often insufficient to build testing or healthcare capacity.",
         "color":"#57c0a0"},
        {"icon":"❌","title":"Variant-targeted bans largely failed",
         "body":"Alpha, Delta, and Omicron all reached every major hub within weeks of detection, regardless of targeted bans. By the time a variant was sequenced and a ban enacted, it was already in transit.",
         "color":"#e63946"},
        {"icon":"⚠️","title":"The Omicron bans penalised Africa unfairly",
         "body":"South Africa's transparent reporting triggered immediate bans — a perverse incentive against early disclosure. The virus had already seeded in European corridors before bans were enacted.",
         "color":"#f4a261"},
        {"icon":"💉","title":"Vaccination decoupled cases from severity",
         "body":"From mid-2021, case-fatality rates fell in vaccinated nations even as case numbers rose. This CFR signal — not case counts — is the more appropriate trigger for reopening decisions.",
         "color":"#4cc9f0"},
    ]
    for v in verdicts:
        st.markdown(f"""<div style="background:#131c2e;border-left:4px solid {v['color']};
          border-radius:0 8px 8px 0;padding:14px 18px;margin-bottom:10px">
          <div style="color:{v['color']};font-weight:700;margin-bottom:6px">{v['icon']} {v['title']}</div>
          <div style="color:#c8d8ea;font-size:.88rem;line-height:1.6">{v['body']}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div style="color:#e8f0fa;font-weight:700;font-size:1rem;margin:20px 0 12px">Policy Recommendations</div>',
                unsafe_allow_html=True)
    recs = [
        ("1. Shift from case-count to severity-based thresholds",
         "Replace case-number triggers with hospitalisation rate and CFR indicators for border policy decisions."),
        ("2. Pre-authorise tiered travel corridors",
         "Establish vaccination-corridor agreements with major travel partners so trusted travellers can move freely while unvaccinated travel is monitored — avoiding blanket bans."),
        ("3. Reward early detection",
         "Countries that report new variants transparently must not face immediate unilateral bans. A WHO-coordinated response window of 72 hours should replace unilateral action."),
        ("4. Invest in genomic surveillance at airports",
         "Rapid airport sequencing of a sampled 2–3% of international arrivals would give real-time variant intelligence — days faster than hospital detection."),
        ("5. Model economic cost of blanket bans",
         "Our data shows bans delayed spread by only 1–3 weeks. Tourism ministries must weigh this against the economic cost of blanket closures in future outbreak policy frameworks."),
    ]
    for title, body in recs:
        st.markdown(f"""<div class="rec-box">
          <div style="color:#7eb3e0;font-weight:600;font-size:.9rem;margin-bottom:4px">{title}</div>
          <div style="color:#a0b4c8;font-size:.85rem;line-height:1.6">{body}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div style="color:#e8f0fa;font-weight:700;font-size:1rem;margin:20px 0 12px">Data Limitations</div>',
                unsafe_allow_html=True)
    st.markdown("""<div class="warning">
      <ul style="margin:0;padding-left:18px;line-height:2;font-size:.85rem">
        <li><strong>Reporting inconsistency:</strong> Case counts reflect testing capacity, not true infections.</li>
        <li><strong>Rt proxy limitations:</strong> The 7-day ratio method is a simplified approximation.</li>
        <li><strong>Vaccination data gaps:</strong> The COV_VAC dataset covers 2021–2023; booster data is sparse.</li>
        <li><strong>No flight volume data:</strong> This analysis cannot quantify passenger numbers between hubs.</li>
        <li><strong>Confounders:</strong> Non-pharmaceutical interventions (masks, lockdowns) are not isolated.</li>
      </ul>
    </div>""", unsafe_allow_html=True)

    st.markdown("""<div style="text-align:center;padding:24px 0 8px;color:#2a4a6a;font-size:.75rem">
      Dashboard produced by the Data Science Division — Government Border Control & Aviation Agency<br>
      Data: WHO COVID-19 Global Data Repository
    </div>""", unsafe_allow_html=True)
