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

st.set_page_config(page_title="Bank Fixed Deposit Predictor", layout="wide")

MAX_MB = 20  # same as server.maxUploadSize in .streamlit/config.toml
THEMES = ["System", "Light", "Dark"]
TIER_ORDER = ["High", "Medium", "Low"]
TIER_COLOURS = ["#1f6fb2", "#e8a33e", "#9c9c9c"]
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


# ---------------------------------------------------------------------------
# Theme: System / Light / Dark
# ---------------------------------------------------------------------------
def theme_switcher():
    """Sidebar toggle. Streamlit keeps each visitor's theme in the browser (localStorage); this sets it and reloads."""
    current = st.query_params.get("theme", "System")
    current = current if current in THEMES else "System"
    choice = st.segmented_control("Theme", THEMES, default=current, key="theme_choice",
                                  help="System follows your phone, computer or browser setting.")
    choice = choice or current
    if choice != current:
        st.query_params["theme"] = choice
    has_param = "theme" in st.query_params
    components.html(f"""
<script>
  const want = "{choice}", hasParam = {str(has_param).lower()};
  const w = window.parent;
  const key = "stActiveTheme-" + w.location.pathname + "-v2";
  let have = "System";
  try {{ have = JSON.parse(w.localStorage.getItem(key)) || "System"; }} catch (e) {{}}
  // this frame is sandboxed and cannot reload the page, so the reload runs as a script in the page itself
  const reloadWith = (theme) => {{
    const u = new URL(w.location.href); u.searchParams.set("theme", theme);
    const s = w.document.createElement("script");
    s.textContent = "window.location.replace(" + JSON.stringify(u.toString()) + ")";
    w.document.body.appendChild(s);
  }};
  if (hasParam && want !== have) {{
    w.localStorage.setItem(key, JSON.stringify(want));
    reloadWith(want);
  }} else if (!hasParam && have !== "System") {{
    reloadWith(have);
  }}
</script>""", height=0)


# ---------------------------------------------------------------------------
# Model and helpers
# ---------------------------------------------------------------------------
@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH), json.loads(METADATA_PATH.read_text())


@st.cache_data(show_spinner=False)
def load_sample():
    return pd.read_csv(SAMPLE_PATH)


def nice(value):
    return NICE.get(value, str(value).capitalize())


def pct(v):
    """Percentage with one decimal (18.5%)."""
    return f"{v * 100:.1f}%"


def predict(frame):
    return model.predict_proba(frame.reindex(columns=RAW_INPUTS))[:, 1]


def tiers(p):
    return np.where(p >= cut_high, "High", np.where(p >= cut_medium, "Medium", "Low"))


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
        "Calls in this campaign": {"campaign": round(t["campaign_contacts"])},
        "Earlier campaign": {"contacted_before": False},
    }
    shown = {
        "Age": f"{values['age']}", "Job": nice(values["job"]), "Marital status": nice(values["marital_status"]),
        "Education": nice(values["education"]), "Credit in default": nice(values["credit_default"]),
        "Balance": f"{values['balance']:,} euros", "Housing loan": nice(values["housing_loan"]),
        "Personal loan": nice(values["personal_loan"]), "Contact type": nice(values["contact_type"]),
        "Calls in this campaign": f"{values['campaign']}",
        "Earlier campaign": (f"contacted, result: {nice(values['prior_outcome']).lower()}"
                             if values["contacted_before"] else "not contacted"),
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
    out = out[out["effect"].abs() >= 0.5]
    return out.reindex(out["effect"].abs().sort_values(ascending=False).index).head(5)


def tier_chart(counts):
    data = pd.DataFrame({"Priority": TIER_ORDER, "Clients": [int(counts.get(t, 0)) for t in TIER_ORDER]})
    return alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=44).encode(
        x=alt.X("Priority:N", sort=TIER_ORDER, title="Call priority", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Clients:Q", title="Clients"),
        color=alt.Color("Priority:N", sort=TIER_ORDER, scale=alt.Scale(domain=TIER_ORDER, range=TIER_COLOURS), legend=None),
        tooltip=["Priority", "Clients"],
    ).properties(height=260)


model, meta = load_model()
options = meta["input_options"]
base_rate = meta["train_rate"]
cutoffs = meta["cutoffs"]
cut_high = cutoffs["Top 10% of the list"]       # tiers: High = top 10% of scores in training
cut_medium = cutoffs["Top 30% of the list"]     # Medium = next 20%

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    theme_switcher()
    st.divider()
    st.header("Who to call")
    rule = st.radio("Calling rule", ["Call budget", "Break-even value", "Custom cut-off"],
                    help="Call budget: call a fixed share of the list, best scores first. "
                         "Break-even value: call anyone whose expected value beats the cost of the call.")
    if rule == "Call budget":
        budget = st.select_slider("Share of the list we can call", ["10%", "20%", "30%"], value="20%")
        call_cut = cutoffs[f"Top {budget} of the list"]
        rule_text = f"the top {budget} of clients by score"
    elif rule == "Break-even value":
        worth = st.slider("One subscription is worth this many calls", 2, 40, int(meta["value_per_subscription"]),
                          help="For example, 50 euros of margin from a deposit against 5 euros of staff time per call is 10.")
        call_cut = 1 / worth
        rule_text = f"anyone with at least a 1 in {worth} chance"
    else:
        call_cut = st.slider("Call clients at or above this chance", 0.02, 0.80, 0.20, 0.01, format="%.2f")
        rule_text = f"anyone at {pct(call_cut)} or above"
    st.markdown(f"**Call cut-off: {pct(call_cut)}**")
    st.caption(f"Call priority tiers: High from {pct(cut_high)}, Medium from {pct(cut_medium)}, Low below that.")

st.title("Bank Fixed Deposit Predictor")
st.write("Estimates how likely a client is to **take a fixed deposit if the bank calls them**, using only what the bank "
         "knows before the call, and ranks a call list so the most promising clients are called first.")

tab_single, tab_batch, tab_model, tab_about = st.tabs(
    ["Check a Client", "Rank a Call List", "Model Performance", "About and Glossary"])

# ---------------------------------------------------------------------------
with tab_single:
    st.subheader("One client")
    t = meta["typical_client"]
    c1, c2, c3 = st.columns(3)
    with c1:
        age = int(st.number_input("Age", 18, 100, 40))
        job = st.selectbox("Job", options["job"], index=options["job"].index(t["job"]), format_func=nice)
        marital = st.selectbox("Marital status", options["marital_status"],
                               index=options["marital_status"].index(t["marital_status"]), format_func=nice)
        education = st.selectbox("Education", options["education"],
                                 index=options["education"].index(t["education"]), format_func=nice)
    with c2:
        balance = int(st.number_input("Average yearly balance (euros)", -10_000, 200_000, 500, step=100,
                                      help="Negative means the account is overdrawn."))
        housing = st.radio("Housing loan?", ["no", "yes"], index=1, horizontal=True, format_func=nice)
        personal = st.radio("Personal loan?", ["no", "yes"], horizontal=True, format_func=nice)
        default = st.radio("Credit in default?", ["no", "yes"], horizontal=True, format_func=nice)
    with c3:
        contact = st.selectbox("How will the bank call?", [c for c in options["contact_type"] if c != "not recorded"],
                               format_func=nice)
        campaign = int(st.number_input("Calls in this campaign, counting the next one", 1, 60, 1,
                                       help="1 means this would be the first call to the client in this campaign."))
        contacted_before = st.checkbox("Contacted in an earlier campaign")
        if contacted_before:
            days_prior = int(st.number_input("Days since that last contact", 1, 900, 180))
            prior_contacts = int(st.number_input("Number of earlier contacts", 1, 60, 1))
            prior_outcome = st.selectbox("Result of the earlier campaign", ["success", "failure", "other", "unknown"],
                                         format_func=nice)
        else:
            days_prior, prior_contacts, prior_outcome = None, 0, None

    if st.button("Estimate the chance of subscribing", type="primary"):
        values = dict(age=age, job=job, marital_status=marital, education=education, credit_default=default,
                      balance=balance, housing_loan=housing, personal_loan=personal, contact_type=contact,
                      campaign=campaign, contacted_before=contacted_before, days_since_prior=days_prior,
                      prior_contacts=prior_contacts, prior_outcome=prior_outcome)
        p = float(predict(pd.DataFrame([raw_client(values)]))[0])
        tier = str(tiers(np.array([p]))[0])
        m1, m2 = st.columns(2)
        m1.metric("Chance of subscribing if called", pct(p))
        m2.metric("Compared with the average client", f"{p / base_rate:.1f} times",
                  help=f"The average client's chance is {pct(base_rate)}.")
        m3, m4 = st.columns(2)
        m3.metric("Call priority", tier)
        m4.metric("Under the current calling rule", "Call" if p >= call_cut else "Not this round")
        if tier == "High":
            st.success("**Call early.** This client is among the most promising 10% of the list. Use an experienced "
                       "agent and have the deposit rates ready.")
        elif tier == "Medium":
            st.info("**Call if the budget allows.** Better than average; worth a call once the High group is done.")
        else:
            st.warning("**Low priority.** Unlikely to subscribe now. Leave for a later campaign or a cheaper channel "
                       "(SMS or email) instead of an agent's time.")
        if campaign > 3:
            st.caption("Note: clients called many times in one campaign rarely subscribe; consider stopping after three calls.")

        drivers = reasons(values, p)
        st.markdown("**Why this estimate?**")
        if drivers.empty:
            st.write("This client looks like a typical client, so no single detail moves the estimate much.")
        else:
            for _, r in drivers.iterrows():
                direction = "raises" if r["effect"] > 0 else "lowers"
                st.write(f"- {r['factor']} ({r['value']}) {direction} the chance by {abs(r['effect']):.1f} percentage points.")
            st.caption("Each effect compares this client with the same client given a typical value instead "
                       f"({nice(t['job']).lower()} job, {nice(t['marital_status']).lower()}, {t['education']} education, "
                       f"a balance of about {round(t['balance']):,} euros, no earlier campaign, called on a "
                       f"{nice(t['contact_type']).lower()}).")
        st.caption("Chances are based on 2008 to 2010 data: 20% means about 20 in 100 similar clients subscribed then.")

# ---------------------------------------------------------------------------
with tab_batch:
    st.subheader("Rank a call list")
    st.write(
        "Upload a CSV with the original column names of the University of California, Irvine (UCI) dataset "
        "(as in the sample file): "
        f"{', '.join(f'`{c}`' for c in RAW_INPUTS)}. Raw values are fine: the model applies the same cleaning used "
        f"in training. Call length, day and month are not needed. Limit: {MAX_ROWS:,} rows and {MAX_MB} MB.")
    uploaded = st.file_uploader("Upload a call list (CSV)", type="csv")
    if st.button("Or try the sample list (300 clients)"):
        st.session_state["use_sample"] = True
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
        st.error(msg)

    if batch is not None and not problems:
        for msg in notes:
            st.warning(msg)
        scored = batch.drop(columns=[TARGET_RAW], errors="ignore").copy()
        scored.insert(0, "row", range(1, len(scored) + 1))
        scored["chance"] = predict(scored).round(4)
        scored["priority"] = tiers(scored["chance"].to_numpy())
        scored["call"] = np.where(scored["chance"] >= call_cut, "yes", "no")
        to_call = scored[scored["call"] == "yes"]

        expected = scored["chance"].sum()
        spread = 1.96 * np.sqrt((scored["chance"] * (1 - scored["chance"])).sum())
        b1, b2 = st.columns(2)
        b1.metric("Clients on the list", f"{len(scored):,}")
        b2.metric("Expected subscriptions if all are called", f"{expected:,.0f}",
                  help=f"Sum of the chances. Likely range {max(expected - spread, 0):,.0f} to {expected + spread:,.0f}.")
        b3, b4 = st.columns(2)
        b3.metric("Clients to call under the rule", f"{len(to_call):,} ({len(to_call) / len(scored):.0%})",
                  help=f"Rule: {rule_text}.")
        b4.metric("Expected subscriptions from those calls",
                  f"{to_call['chance'].sum():,.0f} ({to_call['chance'].sum() / max(expected, 1e-9):.0%} of all)")

        g1, g2 = st.columns(2)
        with g1:
            st.markdown("**Clients by call priority**")
            st.altair_chart(tier_chart(scored["priority"].value_counts()), width="stretch")
        with g2:
            st.markdown("**Expected subscriptions by earlier-campaign result**")
            by_outcome = (scored.assign(earlier=scored.get("poutcome", pd.Series(index=scored.index, dtype=object))
                                        .fillna("none or unknown"))
                          .groupby("earlier")["chance"].agg(clients="size", expected="sum").reset_index())
            st.altair_chart(alt.Chart(by_outcome).mark_bar(cornerRadiusEnd=4, color="#1f6fb2").encode(
                x=alt.X("expected:Q", title="Expected subscriptions"),
                y=alt.Y("earlier:N", sort="-x", title=None),
                tooltip=["earlier", "clients", alt.Tooltip("expected:Q", format=".1f")],
            ).properties(height=260), width="stretch")

        show = ["row", "chance", "priority", "call"] + [c for c in RAW_INPUTS if c in scored]
        st.dataframe(scored.sort_values("chance", ascending=False)[show], width="stretch", hide_index=True,
                     column_config={"row": "Row in file", "priority": "Priority", "call": "Call?",
                                    "chance": st.column_config.ProgressColumn("Chance of subscribing", format="percent",
                                                                              min_value=0, max_value=1)})
        st.download_button("Download the ranked list (CSV)",
                           scored.sort_values("chance", ascending=False).to_csv(index=False).encode("utf-8"),
                           file_name="ranked_call_list.csv", mime="text/csv")

# ---------------------------------------------------------------------------
with tab_model:
    st.subheader("How well does the model work?")
    h = meta["holdout"]
    st.write(
        f"Model: **{meta['model']}**"
        + (" with its raw chances (they were already accurate, so no calibration step was needed)" if meta["calibration"] == "uncalibrated"
           else f" with **{meta['calibration']}** calibration")
        + ". The figures come from "
        f"{meta['holdout_rows']:,} holdout clients kept aside from all training and tuning (clients with identical "
        "details were kept on the same side of the split).")
    k1, k2 = st.columns(2)
    k1.metric("PR-AUC", f"{h['PR-AUC']:.3f}", help=f"Random calling scores about {h['actual rate']:.3f}; 1.0 is perfect.")
    k2.metric("ROC-AUC", f"{h['ROC-AUC']:.3f}", help="0.5 is a coin toss; 1.0 is perfect ranking.")
    k3, k4 = st.columns(2)
    k3.metric("Predicted vs actual subscription rate", f"{pct(h['average predicted'])} vs {pct(h['actual rate'])}")
    k4.metric("Brier score", f"{h['Brier score']:.3f}", help="Average squared gap between chance and outcome; lower is better.")

    lift = pd.DataFrame(meta["lift_table"])
    cap = dict(zip(lift["decile"], lift["cumulative capture"]))
    st.write(f"**Ranking:** calling the top 10% of the holdout list by score reaches **{cap[1]:.0%}** of the subscribers, "
             f"the top 20% reaches **{cap[2]:.0%}** and the top 30% **{cap[3]:.0%}**. Random calling would reach 10%, "
             "20% and 30%.")

    st.markdown("**Calling rules on the holdout clients**")
    ops = pd.DataFrame(meta["holdout_operating"]).T
    ops = ops[["cut-off", "share called", "precision", "recall (capture)", "lift"]].rename(columns={
        "cut-off": "Call at or above", "share called": "Clients called", "precision": "Called who subscribed",
        "recall (capture)": "Subscribers reached", "lift": "Times better than random"})
    st.dataframe(ops.style.format("{:.1%}").format("{:.2f}", subset=["Times better than random"]), width="stretch")

    st.markdown("**Subscription rate by score decile** (decile 1 = highest scores)")
    lift_long = lift.melt(id_vars="decile", value_vars=["actual_rate", "predicted_rate"], var_name="Series",
                          value_name="Rate").replace({"actual_rate": "Actual", "predicted_rate": "Predicted"})
    st.altair_chart(alt.Chart(lift_long).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("decile:O", title="Score decile", axis=alt.Axis(labelAngle=0)), xOffset="Series:N",
        y=alt.Y("Rate:Q", title="Subscription rate", axis=alt.Axis(format="%")),
        color=alt.Color("Series:N", scale=alt.Scale(range=["#1f6fb2", "#e8a33e"])),
        tooltip=["decile", "Series", alt.Tooltip("Rate:Q", format=".1%")],
    ).properties(height=280), width="stretch")

    imp = pd.DataFrame(meta["importance"]).head(8)
    st.markdown("**What the model relies on most** (drop in PR-AUC when a column is shuffled)")
    st.altair_chart(alt.Chart(imp).mark_bar(cornerRadiusEnd=3, color="#1f6fb2").encode(
        x=alt.X("PR-AUC drop:Q", title="Drop in PR-AUC"), y=alt.Y("column:N", sort="-x", title=None),
        tooltip=["column", alt.Tooltip("PR-AUC drop:Q", format=".3f")],
    ).properties(height=260), width="stretch")

    o = meta["out_of_time"]
    st.warning(
        f"**Things change over time.** Trained on calls before May 2009 and tested on later calls, the model still "
        f"ranked well (the top 20% held {o['capture in top 20%']:.0%} of the subscribers) but it predicted a "
        f"{pct(o['average predicted'])} rate when the real rate was {pct(o['actual rate'])}. The ranking can be trusted "
        "more than the exact percentages. Check the model against recent campaigns and retrain it regularly.")

# ---------------------------------------------------------------------------
with tab_about:
    st.subheader("About this tool")
    st.write(
        f"Built from {meta['train_rows'] + meta['holdout_rows']:,} phone calls made by a Portuguese bank between May 2008 "
        "and November 2010 to sell fixed deposits. It uses only what the bank knows **before** a call: the client's "
        "details, loans and balance, how they will be called, how often they have been called in this campaign and "
        "what happened in earlier campaigns. Call length, day and month are left out (see the write-up for why).")
    st.markdown(
        f"""
**How to use it**

- *Check a Client*: one client's chance of subscribing, call priority, the main reasons and a suggested action.
- *Rank a Call List*: upload a list, get it sorted by chance with the number of subscriptions to expect.
- The sidebar sets the calling rule. Use *Call budget* when the team can make a fixed number of calls, and
  *Break-even value* when you know roughly what a subscription is worth compared with a call.

| Term | Meaning |
|---|---|
| Fixed deposit | Money left with the bank for a fixed period at an agreed interest rate. Also called a term deposit or fixed-term deposit (Portugal, the UK and Australia) or a time deposit or certificate of deposit, CD (the USA). |
| Chance of subscribing | The model's probability that the client takes a deposit if called, checked against real outcomes. |
| Call priority | High: top 10% of scores. Medium: the next 20%. Low: the rest. |
| Expected subscriptions | The sum of the chances for a group of clients. |
| PR-AUC | How well subscribers are ranked above non-subscribers when they are rare. |
| ROC-AUC | Chance that a random subscriber scores higher than a random non-subscriber. |
| Lift | How many times better than random calling a group is. |
| Brier score | Average squared gap between chance and outcome (lower is better). |

**Limits:** the data covers 2008 to 2010, when the subscription rate moved from about 5% to over 50%. The ranking held up
when tested on later calls, but the exact percentages drift, so treat them as a guide and check them against recent
results. The value of a subscription is an assumption to replace with the bank's own figures.

**Data source:** Moro, S., Rita, P. and Cortez, P. (2014). *Bank Marketing* [Dataset]. University of California, Irvine (UCI)
Machine Learning Repository.
[https://doi.org/10.24432/C5K306](https://doi.org/10.24432/C5K306). Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Code, notebook, slides and the full write-up: [{meta['repo_url']}]({meta['repo_url']})
"""
    )
    st.caption("A decision aid for the marketing team. Who to call is still the bank staff's decision.")
