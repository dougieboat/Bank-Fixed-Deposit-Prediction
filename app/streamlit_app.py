"""Bank Fixed Deposit Predictor (Streamlit app).

Scores how likely a bank client is to take a fixed deposit if called, using only what the
bank knows before the call, and ranks a whole call list so the most promising clients are
called first. It loads one saved pipeline (cleaning, preparation and model).
"""

import json
import sys
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # the saved pipeline uses the cleaning function in src/

from src.batch_checks import MAX_ROWS, check_batch  # noqa: E402
from src.config import METADATA_PATH, MODEL_PATH, RAW_INPUTS, SAMPLE_PATH, TARGET_RAW  # noqa: E402

st.set_page_config(page_title="Bank Fixed Deposit Predictor", page_icon=":material/savings:",
                   layout="wide", initial_sidebar_state="collapsed")

MAX_MB = 20  # same as server.maxUploadSize in .streamlit/config.toml
# aubergine base, plum accent, emerald highlight, warm grey and rose (this project's own palette)
BASE, PLUM, EMERALD, GREY, ROSE = "#2d1b3d", "#9a56ae", "#14805a", "#7d7585", "#b24c78"
THEMES = {"Light": ":material/light_mode:", "System": ":material/contrast:", "Dark": ":material/dark_mode:"}
TIERS = {"High": PLUM, "Medium": EMERALD, "Low": GREY}
NICE = {  # labels for the dropdown values
    "admin": "Admin", "blue-collar": "Blue-collar", "entrepreneur": "Entrepreneur", "housemaid": "Housemaid",
    "management": "Management", "retired": "Retired", "self-employed": "Self-employed", "services": "Services",
    "student": "Student", "technician": "Technician", "unemployed": "Unemployed", "unknown": "Not known",
    "married": "Married", "single": "Single", "divorced": "Divorced or widowed",
    "primary": "Primary", "secondary": "Secondary", "tertiary": "Tertiary",
    "cellular": "Mobile phone", "telephone": "Landline", "not recorded": "Not recorded",
    "success": "Subscribed", "failure": "Did not subscribe", "other": "Other result",
    "no": "No", "yes": "Yes",
}
COLUMN_LABELS = {  # raw column names in plain words
    "age": "Age", "job": "Job", "marital": "Marital status", "education": "Education", "default": "Credit in default",
    "balance": "Balance", "housing": "Housing loan", "loan": "Personal loan", "contact": "Contact type",
    "campaign": "Calls this campaign", "pdays": "Days since earlier contact", "previous": "Earlier contacts",
    "poutcome": "Earlier campaign result",
}

# ---------------------------------------------------------------------------
# Look and feel
# ---------------------------------------------------------------------------
st.html(f"""
<style>
/* hide the menu and toolbar in the top-right; the theme icons sit there instead */
[data-testid="stMainMenu"], [data-testid="stToolbarActions"], [data-testid="stAppDeployButton"],
[data-testid="stDecoration"] {{ display: none !important; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 3.4rem; max-width: 1180px; }}

/* theme icons, top-right */
.st-key-theme_bar {{ position: fixed; top: 0.65rem; right: 1.1rem; z-index: 1000001; width: auto !important; }}
.st-key-theme_bar button {{ min-height: 2rem; padding: 0.1rem 0.6rem; }}

/* side panel floats over the page instead of pushing it across */
@media (min-width: 768px) {{
  section[data-testid="stSidebar"] {{ position: fixed !important; top: 0; left: 0; z-index: 999992;
                                     height: 100dvh !important; max-height: 100dvh !important;
                                     box-shadow: 6px 0 24px rgba(0, 0, 0, 0.18); }}
}}
/* Streamlit sets the panel's height to auto, so without the lines above its bottom fell off the screen */
[data-testid="stSidebarContent"] {{ height: 100%; overflow-y: auto; }}

/* call priority key at the foot of the side panel */
.fd-tiers {{ border-radius: 10px; border: 1px solid rgba(128,128,128,0.25); padding: 10px 14px; margin-top: 0.3rem;
            font-size: 0.9rem; line-height: 1.5; }}
.fd-tiers-title {{ font-weight: 700; margin-bottom: 4px; }}
.fd-tier {{ display: flex; align-items: baseline; gap: 8px; }}
.fd-tier i {{ width: 9px; height: 9px; border-radius: 2px; flex: none; transform: translateY(-1px) rotate(45deg); }}

/* header banner */
.fd-hero {{ background: radial-gradient(rgba(255,255,255,0.10) 1.2px, transparent 1.3px) 0 0 / 18px 18px,
                        linear-gradient(135deg, {BASE} 0%, #4a2a5e 60%, #6d3a80 100%);
           color: #fff; border-radius: 30px 30px 30px 6px; padding: 30px 34px 26px; position: relative; overflow: hidden;
           margin-bottom: 0.4rem; border-bottom: 5px solid {EMERALD}; }}
.fd-hero::after {{ content: ""; position: absolute; right: -40px; bottom: -90px; width: 260px; height: 260px;
                  border-radius: 50%; background: radial-gradient(circle, rgba(20,128,90,0.55), rgba(20,128,90,0) 70%); }}
.fd-eyebrow {{ text-transform: uppercase; letter-spacing: 0.12em; font-size: 0.75rem; opacity: 0.8; font-weight: 600; }}
.fd-hero h1 {{ color: #fff; font-size: 2.1rem; line-height: 1.2; margin: 0.35rem 0 0.4rem; padding: 0; font-weight: 800; }}
.fd-hero p {{ max-width: 720px; opacity: 0.92; margin: 0 0 1rem; font-size: 1rem; }}
.fd-chips {{ display: flex; flex-wrap: wrap; gap: 10px; }}
.fd-chip {{ background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.24); border-radius: 6px;
           padding: 5px 14px; font-size: 0.85rem; }}
.fd-chip b {{ color: #9ff0cc; }}

/* the calling-rule strip shown on each page */
.fd-rule {{ display: flex; gap: 12px; align-items: center; border-radius: 4px 12px 12px 4px; padding: 10px 16px;
           margin: 0.2rem 0 0.8rem; background: rgba(20,128,90,0.09); border-left: 5px solid {EMERALD}; font-size: 0.93rem; }}
.fd-rule .fd-dot {{ width: 9px; height: 9px; border-radius: 2px; background: {EMERALD}; flex: none; transform: rotate(45deg); }}

/* cards */
[class*="st-key-card_"] {{ border-radius: 10px; border: 1px solid rgba(128,128,128,0.22);
                          background: rgba(154,86,174,0.04); padding: 1.1rem 1.25rem 0.9rem; }}
.fd-kpi {{ border-radius: 10px 10px 4px 4px; padding: 14px 16px 12px; background: rgba(128,128,128,0.08);
          border-bottom: 5px solid var(--accent); height: 100%; }}
.fd-kpi-label {{ font-size: 0.82rem; opacity: 0.75; font-weight: 600; }}
.fd-kpi-value {{ font-size: 1.75rem; font-weight: 800; line-height: 1.25; }}
.fd-kpi-note {{ font-size: 0.8rem; opacity: 0.7; }}
.fd-section {{ font-weight: 700; font-size: 1.02rem; margin: 0 0 0.3rem; }}
.fd-muted {{ opacity: 0.72; font-size: 0.86rem; }}

/* the chance ring */
.fd-gauge {{ position: relative; width: 176px; height: 176px; margin: 4px auto 6px; animation: fd-pop 0.45s ease; }}
.fd-gauge::before {{ content: ""; position: absolute; inset: 0; border-radius: 50%;
                    background: conic-gradient(var(--c) calc(var(--p) * 1%), rgba(128,128,128,0.18) 0);
                    -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 17px), #000 calc(100% - 16px));
                    mask: radial-gradient(farthest-side, transparent calc(100% - 17px), #000 calc(100% - 16px)); }}
.fd-gauge-text {{ position: absolute; inset: 0; display: grid; place-content: center; text-align: center; }}
.fd-gauge-text b {{ font-size: 2.1rem; font-weight: 800; color: var(--c); line-height: 1.1; }}
.fd-gauge-text span {{ font-size: 0.8rem; opacity: 0.7; }}
@keyframes fd-pop {{ from {{ transform: scale(0.92); opacity: 0; }} to {{ transform: scale(1); opacity: 1; }} }}

.fd-badge {{ display: inline-block; border-radius: 6px; padding: 4px 14px; font-weight: 700; font-size: 0.85rem;
            color: #fff; background: var(--c); }}
.fd-empty {{border: 1.5px dashed rgba(127,127,127,.35); border-radius: 10px; padding: 2.6rem 1.6rem;
            text-align: center; opacity: .9}}
.fd-empty-icon {{width: 64px; height: 64px; margin: 0 auto .9rem; border-radius: 50%; display: grid;
                place-items: center; font-size: 1.6rem; font-weight: 800; color: {PLUM};
                background: rgba(154,86,174,.14)}}
.fd-empty p {{margin: .6rem auto 0; max-width: 24rem; line-height: 1.5; opacity: .8}}
.fd-verdict {{ border-radius: 4px 10px 10px 4px; padding: 12px 14px; margin-top: 10px; background: rgba(128,128,128,0.08);
              border-left: 5px solid var(--c); font-size: 0.93rem; }}
.fd-step {{ border-radius: 10px; padding: 16px 18px; background: rgba(128,128,128,0.07); height: 100%; }}
.fd-step b {{ display: block; color: {EMERALD}; font-size: 1.4rem; font-weight: 800; }}
/* let long button labels wrap on narrow screens instead of being cut off */
.stButton button p, .stDownloadButton button p {{ white-space: normal; overflow: visible; text-overflow: clip; }}
</style>
""")


# ---------------------------------------------------------------------------
# Theme icons (Light, System, Dark) and the side panel that opens on hover
# ---------------------------------------------------------------------------
def theme_switcher():
    """Icons in the top-right. Streamlit keeps each visitor's theme in the browser; this sets it and reloads."""
    current = st.query_params.get("theme", "System")
    current = current if current in THEMES else "System"
    with st.container(key="theme_bar"):
        choice = st.segmented_control("Theme", list(THEMES), default=current, key="theme_choice",
                                      format_func=THEMES.get, label_visibility="collapsed")
    choice = choice or current
    if choice != current:
        st.query_params["theme"] = choice
    has_param = "theme" in st.query_params
    components.html(f"""
<script>
  const want = "{choice}", hasParam = {str(has_param).lower()};
  const w = window.parent, d = w.document;
  const key = "stActiveTheme-" + w.location.pathname + "-v2";
  let have = "System";
  try {{ have = JSON.parse(w.localStorage.getItem(key)) || "System"; }} catch (e) {{}}
  // this frame is sandboxed and cannot reload the page, so scripts run in the page itself
  const runInPage = (code) => {{ const s = d.createElement("script"); s.textContent = code; d.body.appendChild(s); }};
  const reloadWith = (theme) => {{
    const u = new URL(w.location.href); u.searchParams.set("theme", theme);
    runInPage("window.location.replace(" + JSON.stringify(u.toString()) + ")");
  }};
  if (hasParam && want !== have) {{
    w.localStorage.setItem(key, JSON.stringify(want));
    reloadWith(want);
  }} else if (!hasParam && have !== "System") {{
    reloadWith(have);
  }}
  // once per page: names on the theme icons, and the side panel opening on hover at the left edge
  if (!w.__fdSetup) {{
    w.__fdSetup = true;
    runInPage(`(function () {{
      const d = document, names = ["Light", "System", "Dark"];
      const label = () => d.querySelectorAll(".st-key-theme_bar button").forEach((b, i) => {{
        if (names[i] && b.title !== names[i]) {{ b.title = names[i]; b.setAttribute("aria-label", names[i] + " theme"); }}
      }});
      new MutationObserver(label).observe(d.body, {{ childList: true, subtree: true }});
      label();
      if (!matchMedia("(hover: hover) and (pointer: fine)").matches) return;   // phones and tablets use the button
      const edge = d.createElement("div");
      Object.assign(edge.style, {{ position: "fixed", left: 0, top: 0, width: "14px", height: "100vh", zIndex: 999991 }});
      d.body.appendChild(edge);
      const panel = () => d.querySelector('[data-testid="stSidebar"]');
      const isOpen = () => panel() && panel().getAttribute("data-collapsed") === "false";
      edge.addEventListener("mouseenter", () => {{
        const open = d.querySelector('[data-testid="stExpandSidebarButton"]');
        if (open && !isOpen()) open.click();
      }});
      let timer = null;
      d.addEventListener("mousemove", (e) => {{
        if (!isOpen()) return;
        const away = e.clientX > panel().getBoundingClientRect().right + 24;
        const dropdownOpen = d.querySelector('[data-baseweb="popover"]');
        if (away && !dropdownOpen) {{
          if (!timer) timer = setTimeout(() => {{
            const close = d.querySelector('[data-testid="stSidebarCollapseButton"] button');
            if (close && isOpen()) close.click();
            timer = null;
          }}, 400);
        }} else {{ clearTimeout(timer); timer = null; }}
      }});
    }})();`);
  }}
</script>""", height=0)


# ---------------------------------------------------------------------------
# Model and helpers
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading the model...")
def load_model():
    return joblib.load(MODEL_PATH), json.loads(METADATA_PATH.read_text())


@st.cache_data(show_spinner=False)
def load_sample():
    return pd.read_csv(SAMPLE_PATH)


def nice(value):
    return NICE.get(value, str(value).capitalize())


def pct(v, digits=1):
    return f"{v * 100:.{digits}f}%"


def predict(frame):
    return model.predict_proba(frame.reindex(columns=RAW_INPUTS))[:, 1]


def tiers(p):
    return np.where(p >= cut_high, "High", np.where(p >= cut_medium, "Medium", "Low"))


def show_chart(chart, height):
    """Charts sit on the cards, so their background is see-through in both themes."""
    st.altair_chart(chart.properties(height=height, background="transparent").configure_view(strokeWidth=0),
                    width="stretch")


def kpi(label, value, note="", accent=PLUM):
    return (f'<div class="fd-kpi" style="--accent:{accent}"><div class="fd-kpi-label">{label}</div>'
            f'<div class="fd-kpi-value">{value}</div><div class="fd-kpi-note">{note}</div></div>')


def kpi_row(cards):
    for col, card in zip(st.columns(len(cards)), cards):
        col.html(kpi(*card))


def past_reach(cut):
    """On the holdout clients: share of the list at or above a chance, and the share of subscribers among them."""
    above = scores[scores["cutoff"] >= cut]
    if above.empty:
        return 0.0, 0.0
    row = above.iloc[-1]
    return row["share"] / 100, row["capture"]


def raw_client(v):
    """Turn the form values into one row with the raw UCI columns."""
    contacted = v["contacted_before"]
    return {
        "age": v["age"], "job": v["job"], "marital": v["marital_status"], "education": v["education"],
        "default": v["credit_default"], "balance": v["balance"], "housing": v["housing_loan"],
        "loan": v["personal_loan"], "contact": None if v["contact_type"] == "not recorded" else v["contact_type"],
        "campaign": v["campaign"],
        "pdays": v["days_since_prior"] if contacted else -1,
        "previous": v["prior_contacts"] if contacted else 0,
        "poutcome": v["prior_outcome"] if contacted else None,
    }


def reasons(values, p):
    """Main reasons for one score: swap one detail at a time for the typical client's value and re-score."""
    t = meta["typical_client"]
    swaps = {
        "Age": {"age": round(t["age"])},
        "Job": {"job": t["job"]},
        "Marital status": {"marital_status": t["marital_status"]},
        "Education": {"education": t["education"]},
        "Credit in default": {"credit_default": t["credit_default"]},
        "Balance": {"balance": round(t["balance"])},
        "Housing loan": {"housing_loan": t["housing_loan"]},
        "Personal loan": {"personal_loan": t["personal_loan"]},
        "Contact type": {"contact_type": t["contact_type"]},
        "Calls this campaign": {"campaign": round(t["campaign_contacts"])},
        "Earlier campaign": {"contacted_before": False},
    }
    shown = {
        "Age": f"{values['age']}", "Job": nice(values["job"]), "Marital status": nice(values["marital_status"]),
        "Education": nice(values["education"]), "Credit in default": nice(values["credit_default"]),
        "Balance": f"{values['balance']:,} euros", "Housing loan": nice(values["housing_loan"]),
        "Personal loan": nice(values["personal_loan"]), "Contact type": nice(values["contact_type"]),
        "Calls this campaign": f"{values['campaign']}",
        "Earlier campaign": (nice(values["prior_outcome"]).lower() if values["contacted_before"] else "none"),
    }
    rows, names = [], []
    for name, swap in swaps.items():
        changed = {**values, **swap}
        if changed != values:
            rows.append(raw_client(changed))
            names.append(name)
    if not rows:
        return pd.DataFrame()
    other_p = predict(pd.DataFrame(rows))
    out = pd.DataFrame({"factor": names, "value": [shown[n] for n in names], "effect": (p - other_p) * 100})
    return out.reindex(out["effect"].abs().sort_values(ascending=False).index)


model, meta = load_model()
options = meta["input_options"]
base_rate = meta["train_rate"]
scores = pd.DataFrame(meta["score_table"])            # calling the top 1% to 100% of the holdout list
share_cut = dict(zip(scores["share"], scores["cutoff"]))
share_capture = dict(zip(scores["share"], scores["capture"]))
cut_high, cut_medium = share_cut[10], share_cut[30]    # High = top 10% of scores, Medium = the next 20%

theme_switcher()

# ---------------------------------------------------------------------------
# Side panel: who to call
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Who to call")
    st.caption("Pick how your team decides who gets a call. The whole app follows this rule.")
    rule = st.radio(
        "How does your team decide?",
        ["A set number of calls", "Call whenever a call pays for itself", "Choose the minimum chance"],
        captions=["Call the most promising part of the list, best first.",
                  "Compare what a deposit earns with what a call costs.",
                  "Call everyone above a chance you choose."])
    if rule.startswith("A set number"):
        share = st.slider("Share of the list the team can call", 5, 50, 20, step=5, format="%d%%")
        call_cut = share_cut[share]
        list_share = share / 100
        rule_short = f"call the top {share}% of the list"
        explain = (f"Your team calls the **top {share}%** of the list, best chances first. On 9,042 past test clients, "
                   f"the top {share}% all had a chance of **{pct(call_cut)} or more**, and they included "
                   f"**{share_capture[share]:.0%} of the people who went on to subscribe**.")
    elif rule.startswith("Call whenever"):
        profit = st.number_input("What one fixed deposit earns the bank (euros)", 1, 10_000,
                                 int(meta.get("value_per_subscription", 50)), step=5)
        cost = st.number_input("What one call costs (euros)", 1, 1_000, int(meta.get("cost_per_call", 5)), step=1,
                               help="Staff time, phone costs and so on.")
        call_cut = min(cost / profit, 0.99)
        list_share = None
        reach_share, reach_capture = past_reach(call_cut)
        rule_short = f"call anyone with at least a {pct(call_cut)} chance"
        explain = (f"A call pays for itself when **chance x {profit:,} euros** is more than **{cost:,} euros**, so the team "
                   f"calls anyone with a chance of **{pct(call_cut)} or more**. On past test clients that meant calling "
                   f"**{reach_share:.0%} of the list** and reaching **{reach_capture:.0%} of the subscribers**.")
    else:
        call_cut = st.slider("Minimum chance to call", 0.02, 0.80, 0.15, 0.01, format="%.2f")
        list_share = None
        reach_share, reach_capture = past_reach(call_cut)
        rule_short = f"call anyone with at least a {pct(call_cut, 0)} chance"
        explain = (f"The team calls anyone with a chance of **{pct(call_cut, 0)} or more**. On past test clients that meant "
                   f"calling **{reach_share:.0%} of the list** and reaching **{reach_capture:.0%} of the subscribers**.")
    with st.container(key="card_rule"):
        st.markdown(f"**Minimum chance to call: {pct(call_cut)}**")
        st.markdown(explain)
    st.html(f"""
<div class="fd-tiers">
  <div class="fd-tiers-title">Call priority</div>
  <div class="fd-tier"><i style="background:{PLUM}"></i><span><b>High</b>: top 10% of chances ({pct(cut_high)} or more)</span></div>
  <div class="fd-tier"><i style="background:{EMERALD}"></i><span><b>Medium</b>: the next 20% ({pct(cut_medium)} or more)</span></div>
  <div class="fd-tier"><i style="background:{GREY}"></i><span><b>Low</b>: the rest</span></div>
</div>""")

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
lift = pd.DataFrame(meta["lift_table"])
st.html(f"""
<div class="fd-hero">
  <div class="fd-eyebrow">Fixed deposit call planner</div>
  <h1>Who should the bank call first?</h1>
  <p>Estimates how likely a client is to take a fixed deposit if the bank calls them, using only what the bank knows
     before the call, and puts a whole call list in order so the most promising clients are called first.</p>
  <div class="fd-chips">
    <span class="fd-chip">Built on <b>{meta['train_rows'] + meta['holdout_rows']:,}</b> past calls</span>
    <span class="fd-chip">Average chance <b>{pct(base_rate)}</b></span>
    <span class="fd-chip">Top 20% of a list holds <b>{share_capture[20]:.0%}</b> of subscribers</span>
  </div>
</div>""")


def rule_strip():
    st.html(f'<div class="fd-rule"><span class="fd-dot"></span><div><b>Calling rule:</b> {rule_short} '
            f'(minimum chance {pct(call_cut)}). Change it in the side panel: move your pointer to the left edge, '
            f'or tap the arrow at the top-left.</div></div>')


tab_single, tab_batch, tab_model, tab_about = st.tabs(
    [":material/person: Check a client", ":material/format_list_numbered: Rank a call list",
     ":material/monitoring: How good is the model?", ":material/info: About"])

# ---------------------------------------------------------------------------
with tab_single:
    rule_strip()
    t = meta["typical_client"]
    left, right = st.columns([1.55, 1], gap="large")
    with left:
        with st.container(key="card_about_client"):
            st.html('<div class="fd-section">About the client</div>')
            c1, c2 = st.columns(2)
            age = int(c1.number_input("Age", 18, 100, 40))
            job = c2.selectbox("Job", options["job"], index=options["job"].index(t["job"]), format_func=nice)
            marital = c1.selectbox("Marital status", options["marital_status"],
                                   index=options["marital_status"].index(t["marital_status"]), format_func=nice)
            education = c2.selectbox("Education", options["education"],
                                     index=options["education"].index(t["education"]), format_func=nice)
        with st.container(key="card_money"):
            st.html('<div class="fd-section">Money and loans</div>')
            balance = int(st.number_input("Average yearly balance (euros)", -10_000, 200_000, 500, step=100,
                                          help="Negative means the account is overdrawn."))
            m1, m2, m3 = st.columns(3)
            housing = m1.radio("Housing loan?", ["no", "yes"], index=1, horizontal=True, format_func=nice)
            personal = m2.radio("Personal loan?", ["no", "yes"], horizontal=True, format_func=nice)
            default = m3.radio("Credit in default?", ["no", "yes"], horizontal=True, format_func=nice)
        with st.container(key="card_campaign"):
            st.html('<div class="fd-section">This call and earlier campaigns</div>')
            k1, k2 = st.columns(2)
            contact = k1.selectbox("How will the bank call?",
                                   [c for c in options["contact_type"] if c != "not recorded"], format_func=nice)
            campaign = int(k2.number_input("Calls this campaign", 1, 60, 1,
                                           help="Counting this call. 1 means this is the first call to the client in this campaign."))
            contacted_before = st.checkbox("Contacted in an earlier campaign")
            if contacted_before:
                e1, e2, e3 = st.columns(3)
                days_prior = int(e1.number_input("Days since that contact", 1, 900, 180))
                prior_contacts = int(e2.number_input("Earlier contacts", 1, 60, 1))
                prior_outcome = e3.selectbox("Result last time", ["success", "failure", "other", "unknown"],
                                             format_func=nice)
            else:
                days_prior, prior_contacts, prior_outcome = None, 0, None
        check_clicked = st.button("Check this client", type="primary", icon=":material/query_stats:",
                                  width="stretch")

    values = dict(age=age, job=job, marital_status=marital, education=education, credit_default=default,
                  balance=balance, housing_loan=housing, personal_loan=personal, contact_type=contact,
                  campaign=campaign, contacted_before=contacted_before, days_since_prior=days_prior,
                  prior_contacts=prior_contacts, prior_outcome=prior_outcome)
    if check_clicked:
        st.session_state["checked_client"] = values
    checked = st.session_state.get("checked_client")
    showing = checked == values          # any change after a check hides the result until the button is pressed again

    with right:
        if not showing:
            st.session_state["last_chance"] = None
            if checked is None:
                message = ("Fill in the client's details, then press <b>Check this client</b> to see their chance "
                           "of taking a fixed deposit.")
            else:
                message = ("The details have changed since the last check. Press <b>Check this client</b> to see "
                           "the new chance.")
            st.html(f'<div class="fd-empty"><div class="fd-empty-icon">%</div>'
                    f'<div class="fd-section">Chance of taking a fixed deposit if called</div><p>{message}</p></div>')
        else:
            p = float(predict(pd.DataFrame([raw_client(values)]))[0])
            tier = str(tiers(np.array([p]))[0])
            st.session_state["last_chance"] = p
            colour = TIERS[tier]
            call_now = p >= call_cut
            with st.container(key="card_result"):
                st.html(f"""
    <div style="text-align:center">
      <div class="fd-section">Chance of taking a fixed deposit if called</div>
      <div class="fd-gauge" style="--p:{p * 100:.1f}; --c:{colour}">
        <div class="fd-gauge-text"><b>{pct(p)}</b><span>{p / base_rate:.1f} x the average</span></div>
      </div>
      <span class="fd-badge" style="--c:{colour}">{tier} priority</span>
    </div>
    <div class="fd-verdict" style="--c:{EMERALD if call_now else GREY}">
      <b>{'Call this client in this round.' if call_now else 'Not in this round.'}</b>
      {'The chance is above the minimum of ' + pct(call_cut) + '.' if call_now
       else 'The chance is below the minimum of ' + pct(call_cut) + ' set by the calling rule.'}
    </div>""")
                if tier == "High":
                    st.success("**Call early.** Among the most promising 10% of clients. Use an experienced agent and have "
                               "the deposit rates ready.", icon=":material/call:")
                elif tier == "Medium":
                    st.info("**Call once the High group is done.** Better than average.", icon=":material/schedule:")
                else:
                    st.warning("**Low priority.** Unlikely to subscribe now. A cheaper channel (SMS or email) or a later "
                               "campaign makes more sense than an agent's time.", icon=":material/sms:")
                if campaign > 5:
                    st.caption("Clients called more than five times in one campaign rarely subscribe.")

            compared = reasons(values, p)
            drivers = compared[compared["effect"].abs() >= 0.5].head(6).copy() if not compared.empty else compared
            little = [] if compared.empty else compared.loc[compared["effect"].abs() < 0.5, "factor"].tolist()
            with st.container(key="card_reasons"):
                st.html('<div class="fd-section">What moves this estimate</div>')
                if drivers.empty:
                    st.write("This client looks like a typical client, so no single detail moves the estimate much.")
                else:
                    drivers["label"] = drivers["factor"] + ": " + drivers["value"]
                    drivers["direction"] = np.where(drivers["effect"] > 0, "raises the chance", "lowers the chance")
                    base = alt.Chart(drivers).encode(
                        y=alt.Y("label:N", sort=None, title=None, axis=alt.Axis(labelLimit=220)),
                        x=alt.X("effect:Q", title="Percentage points", axis=alt.Axis(tickCount=5)),
                        tooltip=[alt.Tooltip("label:N", title="Detail"), alt.Tooltip("direction:N", title="Effect"),
                                 alt.Tooltip("effect:Q", title="Points", format="+.1f")])
                    bars = base.mark_bar(cornerRadius=4, height=18).encode(
                        color=alt.Color("direction:N", legend=None,
                                        scale=alt.Scale(domain=["raises the chance", "lowers the chance"],
                                                        range=[PLUM, EMERALD])))
                    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=GREY).encode(x="x:Q")
                    show_chart(bars + zero, 40 * len(drivers) + 60)
                    st.caption("Each bar compares this client with the same client given a typical value instead "
                               f"({nice(t['job']).lower()}, {nice(t['marital_status']).lower()}, {t['education']} education, "
                               f"about {round(t['balance']):,} euros, no earlier campaign).")
                if little:
                    st.caption(f"Also checked, but barely moved the estimate (less than half a point): "
                               f"{', '.join(little).lower()}. Details that match the typical client are not compared.")
    st.caption("Chances come from 2008 to 2010 calls: 20% means about 20 in every 100 similar clients subscribed then.")

# ---------------------------------------------------------------------------
with tab_batch:
    rule_strip()
    u1, u2 = st.columns([2.2, 1], gap="large")
    with u1:
        uploaded = st.file_uploader("Upload a call list (CSV)", type="csv",
                                    help=f"Up to {MAX_ROWS:,} rows and {MAX_MB} MB. Commas or semicolons both work.")
    with u2:
        st.html('<div class="fd-section">No file to hand?</div>')
        if st.button("Try the sample list (300 clients)", icon=":material/play_arrow:", width="stretch"):
            st.session_state["use_sample"] = True
        st.download_button("Download the sample file", load_sample().to_csv(index=False).encode("utf-8"),
                           file_name="sample_call_list.csv", mime="text/csv", icon=":material/download:",
                           width="stretch")
    with st.expander("What the file needs"):
        st.markdown(
            "The column names from the University of California, Irvine (UCI) Bank Marketing data, as in the sample "
            f"file: {', '.join(f'`{c}`' for c in RAW_INPUTS)}. Raw values are fine: the model cleans them the same way "
            "it did in training. Call length, day and month are not needed. The file is checked first and any problem "
            "is explained.")
    if uploaded is not None:
        st.session_state["use_sample"] = False

    batch, problems = None, []
    if uploaded is not None:
        if uploaded.size > MAX_MB * 1024 * 1024:
            problems.append(f"The file is larger than {MAX_MB} MB.")
        else:
            try:
                batch = pd.read_csv(uploaded, sep=None, engine="python")   # sep=None: commas or semicolons
            except Exception:  # noqa: BLE001
                problems.append("The file could not be read as a CSV.")
    elif st.session_state.get("use_sample"):
        batch = load_sample()

    notes = []
    if batch is not None:
        found, notes = check_batch(batch)
        problems += found
    for msg in problems:
        st.error(msg, icon=":material/error:")

    if batch is not None and not problems:
        for msg in notes:
            st.warning(msg, icon=":material/warning:")
        scored = batch.drop(columns=[TARGET_RAW], errors="ignore").copy()
        scored.insert(0, "row", range(1, len(scored) + 1))
        scored["chance"] = predict(scored).round(4)
        scored["priority"] = tiers(scored["chance"].to_numpy())
        scored = scored.sort_values("chance", ascending=False).reset_index(drop=True)
        if list_share is not None:   # a set number of calls: the top share of this list
            scored["call"] = scored.index < round(len(scored) * list_share)
        else:
            scored["call"] = scored["chance"] >= call_cut
        st.session_state["scored_rows"] = len(scored)
        to_call = scored[scored["call"]]
        expected = scored["chance"].sum()
        reached = to_call["chance"].sum()

        kpi_row([
            ("Clients on the list", f"{len(scored):,}", "", BASE),
            ("Clients to call", f"{len(to_call):,}", f"{len(to_call) / len(scored):.0%} of the list", PLUM),
            ("Expected subscriptions from those calls", f"{reached:,.0f}",
             f"out of {expected:,.0f} if everyone were called", EMERALD),
            ("Subscribers reached", f"{reached / max(expected, 1e-9):.0%}",
             f"with {len(to_call) / len(scored):.0%} of the calls", ROSE),
        ])
        st.write("")

        g1, g2 = st.columns([1.6, 1], gap="large")
        with g1, st.container(key="card_curve"):
            st.html('<div class="fd-section">Each extra call finds fewer subscribers</div>'
                    '<div class="fd-muted">Share of the expected subscribers found as you call further down the list, '
                    'best chances first. The dashed line is calling in random order.</div>')
            curve = pd.DataFrame({"share": np.arange(1, len(scored) + 1) / len(scored),
                                  "found": scored["chance"].cumsum() / expected})
            curve = curve.iloc[np.unique(np.linspace(0, len(curve) - 1, 101).round().astype(int))]
            curve = pd.concat([pd.DataFrame({"share": [0.0], "found": [0.0]}), curve])
            here = pd.DataFrame({"share": [len(to_call) / len(scored)], "found": [reached / max(expected, 1e-9)]})
            line = alt.Chart(curve).mark_area(line={"color": PLUM, "strokeWidth": 3}, color=alt.Gradient(
                gradient="linear", stops=[alt.GradientStop(color="rgba(154,86,174,0.05)", offset=0),
                                          alt.GradientStop(color="rgba(154,86,174,0.35)", offset=1)],
                x1=1, x2=1, y1=1, y2=0)).encode(
                x=alt.X("share:Q", title="Share of the list called", axis=alt.Axis(format="%")),
                y=alt.Y("found:Q", title="Subscribers found", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
                tooltip=[alt.Tooltip("share:Q", title="List called", format=".0%"),
                         alt.Tooltip("found:Q", title="Subscribers found", format=".0%")])
            diag = alt.Chart(pd.DataFrame({"share": [0, 1], "found": [0, 1]})).mark_line(
                color=GREY, strokeDash=[5, 5]).encode(x="share:Q", y="found:Q")
            dot = alt.Chart(here).mark_point(size=180, filled=True, color=EMERALD).encode(
                x="share:Q", y="found:Q",
                tooltip=[alt.Tooltip("share:Q", title="Your rule calls", format=".0%"),
                         alt.Tooltip("found:Q", title="and finds", format=".0%")])
            label = alt.Chart(here).mark_text(align="left", dx=12, dy=12, color=EMERALD, fontWeight="bold").encode(
                x="share:Q", y="found:Q", text=alt.value("your calling rule"))
            show_chart(line + diag + dot + label, 300)
        with g2, st.container(key="card_tiers"):
            st.html('<div class="fd-section">Clients by call priority</div>')
            counts = scored["priority"].value_counts().reindex(list(TIERS), fill_value=0).reset_index()
            counts.columns = ["priority", "clients"]
            show_chart(alt.Chart(counts).mark_arc(innerRadius=58, cornerRadius=4).encode(
                theta="clients:Q",
                color=alt.Color("priority:N", sort=list(TIERS),
                                scale=alt.Scale(domain=list(TIERS), range=list(TIERS.values())),
                                legend=alt.Legend(orient="bottom", title=None)),
                tooltip=["priority", "clients"]), 280)

        st.write("")
        f1, f2 = st.columns([2, 1])
        with f1:
            st.html('<div class="fd-section">The ranked list</div>')
        view = f2.segmented_control("Show", ["Everyone", "To call", "High priority"], default="Everyone",
                                    label_visibility="collapsed")
        shown = scored if view in (None, "Everyone") else (to_call if view == "To call"
                                                           else scored[scored["priority"] == "High"])
        cols = ["row", "chance", "priority", "call"] + [c for c in RAW_INPUTS if c in scored]
        st.dataframe(shown[cols], width="stretch", hide_index=True, height=420,
                     column_config={"row": st.column_config.NumberColumn("Row in file", width="small"),
                                    "chance": st.column_config.ProgressColumn("Chance", format="percent",
                                                                              min_value=0, max_value=1),
                                    "priority": "Priority", "call": st.column_config.CheckboxColumn("Call?"),
                                    **{c: COLUMN_LABELS[c] for c in RAW_INPUTS}})
        st.download_button("Download the ranked list (CSV)", scored.to_csv(index=False).encode("utf-8"),
                           file_name="ranked_call_list.csv", mime="text/csv", type="primary",
                           icon=":material/download:")
    elif batch is None and not problems:
        st.info("Upload a call list or try the sample to see it ranked.", icon=":material/upload_file:")

# ---------------------------------------------------------------------------
with tab_model:
    h = meta["holdout"]
    st.markdown(
        f"Tested on **{meta['holdout_rows']:,} clients the model never saw** during training or tuning. "
        f"The model is **{meta['model']}**, using only what the bank knows before a call.")
    kpi_row([
        ("Top 20% of the list", f"{share_capture[20]:.0%}", "of all subscribers reached (random: 20%)", PLUM),
        ("Top 10% of the list", f"{lift.iloc[0]['actual_rate']:.0%}", "of those clients subscribed "
         f"(average: {pct(h['actual rate'], 0)})", EMERALD),
        ("Predicted vs real", f"{pct(h['average predicted'])} vs {pct(h['actual rate'])}",
         "predicted and real subscription rate", ROSE),
        ("Ranking score (PR-AUC)", f"{h['PR-AUC']:.2f}", f"random calling: {h['actual rate']:.2f}", BASE),
    ])
    st.write("")
    p1, p2 = st.columns(2, gap="large")
    with p1, st.container(key="card_capture"):
        st.html('<div class="fd-section">Calling in model order against random order</div>'
                '<div class="fd-muted">Hover over the line to read off any share of the list.</div>')
        cap = pd.concat([pd.DataFrame({"share": [0], "capture": [0.0]}), scores[["share", "capture"]]])
        cap["share"] = cap["share"] / 100
        hover = alt.selection_point(fields=["share"], nearest=True, on="pointerover", empty=False)
        base = alt.Chart(cap).encode(x=alt.X("share:Q", title="Share of the list called", axis=alt.Axis(format="%")),
                                     y=alt.Y("capture:Q", title="Subscribers reached", axis=alt.Axis(format="%")))
        chart = (base.mark_line(color=PLUM, strokeWidth=3)
                 + base.mark_point(size=90, filled=True, color=EMERALD).encode(
                     opacity=alt.condition(hover, alt.value(1), alt.value(0)),
                     tooltip=[alt.Tooltip("share:Q", title="Called", format=".0%"),
                              alt.Tooltip("capture:Q", title="Subscribers reached", format=".0%")]).add_params(hover)
                 + alt.Chart(pd.DataFrame({"share": [0, 1], "capture": [0, 1]})).mark_line(
                     color=GREY, strokeDash=[5, 5]).encode(x="share:Q", y="capture:Q"))
        show_chart(chart, 300)
    with p2, st.container(key="card_deciles"):
        st.html('<div class="fd-section">Predicted and real subscription rate</div>'
                '<div class="fd-muted">Clients split into ten equal groups by chance (1 = highest).</div>')
        lift_long = lift.melt(id_vars="decile", value_vars=["actual_rate", "predicted_rate"], var_name="Series",
                              value_name="Rate").replace({"actual_rate": "Real", "predicted_rate": "Predicted"})
        show_chart(alt.Chart(lift_long).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("decile:O", title="Group (1 = highest chances)", axis=alt.Axis(labelAngle=0)), xOffset="Series:N",
            y=alt.Y("Rate:Q", title="Subscription rate", axis=alt.Axis(format="%")),
            color=alt.Color("Series:N", scale=alt.Scale(domain=["Real", "Predicted"], range=[PLUM, EMERALD]),
                            legend=alt.Legend(orient="top", title=None)),
            tooltip=["decile", "Series", alt.Tooltip("Rate:Q", format=".1%")]), 300)

    p3, p4 = st.columns(2, gap="large")
    with p3, st.container(key="card_importance"):
        st.html('<div class="fd-section">What the model relies on most</div>'
                '<div class="fd-muted">How much worse the ranking gets when one detail is shuffled.</div>')
        imp = pd.DataFrame(meta["importance"]).head(8)
        imp["detail"] = imp["column"].map(COLUMN_LABELS).fillna(imp["column"])
        show_chart(alt.Chart(imp).mark_bar(cornerRadiusEnd=4, color=PLUM, height=18).encode(
            x=alt.X("PR-AUC drop:Q", title="Drop in ranking score"), y=alt.Y("detail:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)),
            tooltip=["detail", alt.Tooltip("PR-AUC drop:Q", title="Drop", format=".3f")]), 290)
    with p4, st.container(key="card_time"):
        o = meta["out_of_time"]
        st.html('<div class="fd-section">Things change over time</div>')
        st.markdown(
            f"Trained on calls before May 2009 and tested on later calls, the model still put clients in a good "
            f"order: the top 20% held **{o['capture in top 20%']:.0%}** of the subscribers. But it predicted a "
            f"**{pct(o['average predicted'])}** rate when the real rate was **{pct(o['actual rate'])}**, because the "
            "bank's results improved a lot over those years.")
        st.markdown("**So:** trust the order of the list more than the exact percentages, compare expected and real "
                    "results after each campaign, and retrain when they drift apart.")

# ---------------------------------------------------------------------------
with tab_about:
    s1, s2, s3 = st.columns(3)
    s1.html('<div class="fd-step"><b>1</b>Set the calling rule in the side panel: a set number of calls, '
            'calls that pay for themselves, or your own minimum chance.</div>')
    s2.html('<div class="fd-step"><b>2</b>Check one client to see the chance, the call priority and what moves '
            'the estimate.</div>')
    s3.html('<div class="fd-step"><b>3</b>Upload a call list to get it ranked, see who to call and download '
            'the result.</div>')
    st.write("")
    st.markdown(
        f"Built from {meta['train_rows'] + meta['holdout_rows']:,} phone calls made by a Portuguese bank between May 2008 "
        "and November 2010 to sell fixed deposits. It uses only what the bank knows **before** a call: the client's "
        "details, loans and balance, how they will be called, how often they have been called in this campaign and "
        "what happened in earlier campaigns. Call length, day and month are left out.")
    with st.expander("Words used in the app"):
        st.markdown("""
| Term | Meaning |
|---|---|
| Fixed deposit | Money left with the bank for a fixed period at an agreed interest rate. Also called a term deposit or fixed-term deposit (Portugal, the UK and Australia) or a time deposit or certificate of deposit, CD (the USA). |
| Chance of subscribing | How likely the client is to take a fixed deposit if called, checked against real outcomes. |
| Call priority | High: the top 10% of chances. Medium: the next 20%. Low: the rest. |
| Minimum chance to call | The lowest chance the calling rule still calls. |
| Expected subscriptions | The chances added up for a group of clients. |
| Subscribers reached | Of everyone on the list likely to subscribe, the share the calls would reach. |
| PR-AUC | A score for how well subscribers are put near the top of the list when they are rare. Random order scores about 0.12. |
""")
    with st.expander("Limits"):
        st.markdown("The data covers 2008 to 2010, when the subscription rate moved from about 5% to over 50%. The "
                    "order of the list held up when tested on later calls, but the exact percentages drift, so treat "
                    "them as a guide and check them against recent results. The earnings and cost of a call in the "
                    "side panel are examples to replace with the bank's own figures.")
    st.markdown(
        "**Data source:** Moro, S., Rita, P. and Cortez, P. (2014). *Bank Marketing* [Dataset]. University of "
        "California, Irvine (UCI) Machine Learning Repository. [https://doi.org/10.24432/C5K306]"
        "(https://doi.org/10.24432/C5K306). Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).")
    st.markdown(f"Code, notebook, slides and the full report: [{meta['repo_url']}]({meta['repo_url']})")
    st.caption("A decision aid for the marketing team. Who to call is still the bank staff's decision.")
