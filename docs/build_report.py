"""Builds docs/Bank_Fixed_Deposit_Report.pdf, the detailed project write-up.

Numbers come from notebooks/outputs/results.json (written by the notebook) and
model/model_metadata.json (written by src.train), charts from notebooks/figures, and the
objectives, insights and recommendations from presentation/insights.json (shared with the deck).

Usage, from the repository root:  python docs/build_report.py
"""

import json
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "notebooks" / "figures"
OUT = ROOT / "docs" / "Bank_Fixed_Deposit_Report.pdf"
R = json.loads((ROOT / "notebooks" / "outputs" / "results.json").read_text())
M = json.loads((ROOT / "model" / "model_metadata.json").read_text())
N = json.loads((ROOT / "presentation" / "insights.json").read_text())

NAVY, BLUE, ORANGE, GREY, LIGHT = (colors.HexColor(c) for c in ("#14213d", "#1f6fb2", "#e8772e", "#5f6b7a", "#f3f5f9"))
PAGE_W, PAGE_H = A4
MARGIN = 2.2 * cm
TEXT_W = PAGE_W - 2 * MARGIN

base = getSampleStyleSheet()
S = {
    "body": ParagraphStyle("body", parent=base["BodyText"], fontName="Helvetica", fontSize=11, leading=16, spaceAfter=8),
    "bullet": ParagraphStyle("bullet", parent=base["BodyText"], fontName="Helvetica", fontSize=11, leading=16,
                             leftIndent=14, bulletIndent=2, spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=23, textColor=NAVY, spaceBefore=6,
                         spaceAfter=10, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13.5, leading=18, textColor=BLUE, spaceBefore=10,
                         spaceAfter=6, keepWithNext=1),
    "caption": ParagraphStyle("caption", fontName="Helvetica-Oblique", fontSize=9.5, leading=13, textColor=GREY,
                              spaceBefore=3, spaceAfter=12),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9.5, leading=12.5),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=9.5, leading=12.5, textColor=colors.white),
    "callout": ParagraphStyle("callout", fontName="Helvetica", fontSize=11, leading=16, backColor=LIGHT,
                              borderPadding=(8, 10, 8, 10), spaceBefore=6, spaceAfter=14, leftIndent=4, rightIndent=4),
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=28, leading=34, textColor=colors.white),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=14, leading=20,
                               textColor=colors.HexColor("#cadcfc")),
}
story = []
fig_no = [0]


def pct(v, d=1):
    return f"{v * 100:.{d}f}%"


def p(text, style="body"):
    story.append(Paragraph(text, S[style]))


def bullets(items):
    for item in items:
        story.append(Paragraph(item, S["bullet"], bulletText="•"))
    story.append(Spacer(1, 4))


def h1(text):
    story.append(PageBreak())
    story.append(Paragraph(text, S["h1"]))


def h2(text):
    story.append(Paragraph(text, S["h2"]))


def figure(name, caption, width=TEXT_W, max_h=15 * cm):
    path = FIG / name
    iw, ih = ImageReader(str(path)).getSize()
    height = width * ih / iw
    if height > max_h:
        width, height = width * max_h / height, max_h
    fig_no[0] += 1
    story.append(KeepTogether([Image(str(path), width=width, height=height),
                               Paragraph(f"Figure {fig_no[0]}. {caption}", S["caption"])]))


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), S["cellb"] if header and i == 0 else S["cell"]) for c in row]
            for i, row in enumerate(rows)]
    t = Table(data, colWidths=[w * TEXT_W for w in widths], repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d5dae3")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT])]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    t.setStyle(TableStyle(style))
    # keep a sub-heading or a line ending in ':' together with the table that follows it
    lead = []
    if story and isinstance(story[-1], Paragraph) and story[-1].text.rstrip().endswith(":"):
        lead.insert(0, story.pop())
    if story and isinstance(story[-1], Paragraph) and story[-1].style.name == "h2":
        lead.insert(0, story.pop())
    if len(rows) <= 14:
        story.append(KeepTogether(lead + [t, Spacer(1, 10)]))
    else:
        story.extend([CondPageBreak(6 * cm)] + lead + [t, Spacer(1, 10)])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(GREY)
    canvas.drawString(MARGIN, 1.2 * cm, "Bank fixed deposit prediction: who to call first")
    canvas.drawRightString(PAGE_W - MARGIN, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def on_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    canvas.setFillColor(ORANGE)
    canvas.rect(MARGIN, PAGE_H - 6.7 * cm, 3 * cm, 0.18 * cm, fill=1, stroke=0)
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Shared numbers
# ---------------------------------------------------------------------------
data, split, hold, oot = R["data"], R["split"], R["holdout"], R["out_of_time"]
lift = R["lift_table"]
cap = {r["decile"]: r["cumulative capture"] for r in lift}
ops = R["holdout_operating"]
final = R["final_model"]
cal = R["calibration_table"]
fc = {r["group"]: r for r in R["forecast"]}
overall = fc["all clients: all"]
SOURCE = ('Moro, S., Rita, P. and Cortez, P. (2014). <i>Bank Marketing</i> [Dataset]. University of California, Irvine (UCI) Machine Learning Repository. '
          '<link href="https://doi.org/10.24432/C5K306" color="#1f6fb2">https://doi.org/10.24432/C5K306</link>. '
          'Licensed under <link href="https://creativecommons.org/licenses/by/4.0/" color="#1f6fb2">CC BY 4.0</link>.')

# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
story += [Spacer(1, 5.2 * cm),
          Paragraph("Who Should the Bank Call First?", S["title"]), Spacer(1, 6),
          Paragraph("Predicting which clients will take a fixed deposit before the call is made, so a fixed call "
                    "budget brings in more subscriptions", S["subtitle"]),
          Spacer(1, 6.5 * cm),
          Paragraph("Detailed project report", S["subtitle"]),
          Paragraph("Douglas Boateng", S["subtitle"]),
          Paragraph(date.today().strftime("%B %Y"), S["subtitle"]),
          Spacer(1, 14),
          Paragraph(f'Live app: <link href="{M["app_url"]}" color="#e8772e">{M["app_url"]}</link>', S["subtitle"]),
          Paragraph(f'Code and notebook: <link href="{M["repo_url"]}" color="#e8772e">{M["repo_url"]}</link>',
                    S["subtitle"])]

# ---------------------------------------------------------------------------
# Contents and executive summary
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("Contents", S["h1"]))
bullets(["Executive summary", "1. Introduction", "2. Objectives", "3. The data and how it was cleaned",
         "4. Missing values", "5. What drives subscription", "6. Leakage and the calendar: what the model may use",
         "7. Validation design: why the results can be trusted", "8. Model comparison, calibration and cut-offs",
         "9. Results on unseen clients", "10. Insights", "11. Recommendations", "12. Limitations and risks",
         "13. Using the app", "Appendix A. Glossary", "Appendix B. Cleaning rules", "Appendix C. Metric definitions",
         "Appendix D. Data source and licence"])

story.append(PageBreak())
story.append(Paragraph("Executive summary", S["h1"]))
for para in N["summary"]:
    p(para)
story.append(Paragraph(N["headline"], S["callout"]))
p("<b>Key findings</b>")
bullets([f"<b>{i['headline']}.</b> {i['slide']} ({i['objective']})" for i in N["insights"]])
p("<b>Top recommendations</b>")
bullets([f"<b>{r['headline']}.</b> {r['slide']} ({r['insight']}, {r['objective']})" for r in N["recommendations"]])

# ---------------------------------------------------------------------------
# 1. Introduction
# ---------------------------------------------------------------------------
h1("1. Introduction")
for para in N["introduction"]:
    p(para)
h2("The data")
table([["Item", "Detail"],
       ["Dataset", "Bank Marketing, University of California, Irvine (UCI) Machine Learning Repository (dataset 222), full version (bank-full)"],
       ["Rows", f"{data['rows']:,} phone calls, one per client, in date order from May 2008 to November 2010"],
       ["Columns", "16 inputs (client details, loans and balance, last contact, earlier campaigns) and the outcome"],
       ["Outcome", f"Did the client subscribe to a fixed deposit? {pct(data['subscription_rate'])} did"],
       ["How it was loaded", "With the ucimlrepo package (fetch_ucirepo(id=222)); a copy is kept in the repository"],
       ["Source", SOURCE]], [0.22, 0.78])
p("Only the full version was used. The 10% sample (bank.csv) and the bank-additional files, which have different "
  "columns, were not combined with it.")

# ---------------------------------------------------------------------------
# 2. Objectives
# ---------------------------------------------------------------------------
h1("2. Objectives")
p("Five objectives were set at the start, one for each business question in the brief. Each is traced through the "
  "work to at least one insight and one recommendation.")
table([["No.", "Objective", "Work done (report section)"]] +
      [[o["id"], o["title"], o["work"]] for o in N["objectives"]], [0.08, 0.5, 0.42])
h2("Traceability: objective to insight to recommendation")
trace = []
for o in N["objectives"]:
    ins = [i for i in N["insights"] if o["id"] in i["objective"]]
    recs = [r for r in N["recommendations"] if o["id"] in r["objective"]]
    trace.append([o["id"], "; ".join(f"{i['id']}: {i['headline']}" for i in ins),
                  "; ".join(f"{r['id']}: {r['headline']}" for r in recs)])
table([["Objective", "Insights", "Recommendations"]] + trace, [0.12, 0.44, 0.44])

# ---------------------------------------------------------------------------
# 3. Data and cleaning
# ---------------------------------------------------------------------------
h1("3. The data and how it was cleaned")
p("Every numeric column was plotted before anything was changed, each problem was fixed with a fixed rule, and the "
  "same charts were drawn again with the same bins and axes.")
figure("histograms_before_after.png", "The same histograms before (grey, left) and after (blue, right) cleaning. "
                                      "Skewness and the number of values are shown in each title.", max_h=17 * cm)
for para in N["cleaning_notes"]:
    p(para)
h2("3.1 The cleaning rules")
table([["Column", "Problem", "Rule"]] + [[c["field"], c["problem"], c["rule"]] for c in N["cleaning_rules"]],
      [0.18, 0.4, 0.42])
p("Every rule is fixed (nothing is calculated from the data), so it can run before the data is split, inside the "
  "saved model and inside the app, and give the same result for one client or a whole file.")

# ---------------------------------------------------------------------------
# 4. Missing values
# ---------------------------------------------------------------------------
h1("4. Missing values")
table([["Column", "Missing", "Rate if missing", "Rate if present", "Decision"]] + N["missing_table"],
      [0.18, 0.12, 0.15, 0.15, 0.4])
for para in N["missing_notes"]:
    p(para)

# ---------------------------------------------------------------------------
# 5. Drivers
# ---------------------------------------------------------------------------
h1("5. What drives subscription (O1, O2, O3)")
p(f"Each chart shows the subscription rate per group with the number of calls (n). The dashed line is the "
  f"{pct(data['subscription_rate'])} average; blue bars are above it and grey bars below.")
figure("rate_by_client.png", "Subscription rate by job, age band, education, marital status, balance and credit "
                             "default.", max_h=19 * cm)
for para in N["driver_notes_client"]:
    p(para)
figure("rate_by_contact.png", "Subscription rate by contact type, calls in this campaign, earlier-campaign outcome "
                              "and whether the client was contacted before.")
for para in N["driver_notes_contact"]:
    p(para)

# ---------------------------------------------------------------------------
# 6. Leakage and calendar
# ---------------------------------------------------------------------------
h1("6. Leakage and the calendar: what the model may use (O4)")
p("A model that will be used <b>before</b> a call can only use what is known before the call. Two kinds of column "
  "fail that test.")
h2("6.1 Call length")
figure("rate_by_call_length.png", "Subscription rate by call length. Call length is only known after the call.",
       TEXT_W * 0.75)
p(N["duration_note"])
h2("6.2 When the call was made")
figure("calls_and_rate_over_time.png", "Calls per month (bars) and subscription rate (line), May 2008 to "
                                       "November 2010.")
table([["Year", "Calls", "Subscription rate"]] +
      [[y, f"{data['calls_by_year'][y]:,}", pct(data["rate_by_year"][y])] for y in data["rate_by_year"]],
      [0.3, 0.35, 0.35])
p(N["time_note"])
cc = R["calendar_check"]
table([["Inputs", "Random CV PR-AUC", "Out-of-time PR-AUC", "Out-of-time ROC-AUC"]] +
      [[k, f"{v['random CV PR-AUC']:.3f}", f"{v['out-of-time PR-AUC']:.3f}", f"{v['out-of-time ROC-AUC']:.3f}"]
       for k, v in cc.items()], [0.4, 0.2, 0.2, 0.2])
p(N["calendar_note"])

# ---------------------------------------------------------------------------
# 7. Validation design
# ---------------------------------------------------------------------------
h1("7. Validation design: why the results can be trusted (O4)")
bullets(N["validation_points"])

# ---------------------------------------------------------------------------
# 8. Models
# ---------------------------------------------------------------------------
h1("8. Model comparison, calibration and cut-offs (O5)")
figure("model_comparison.png", "Cross-validated PR-AUC of each model with its best imbalance strategy (grouped "
                               "5-fold CV, training data). Error bars show one standard deviation across folds.")
best = {}
for r in R["model_comparison"]:
    best.setdefault(r["model"], r)
table([["Model", "Best strategy", "CV PR-AUC (SD)", "CV ROC-AUC"]] +
      [[k, v["strategy"], f"{v['PR-AUC']:.3f} ({v['PR-AUC SD']:.3f})", f"{v['ROC-AUC']:.3f}"] for k, v in best.items()],
      [0.3, 0.2, 0.28, 0.22])
p(N["model_note"])
tun = R["tuning"]
table([["Model", "Strategy", "PR-AUC with defaults", "PR-AUC after tuning"]] +
      [[k, v["strategy"], f"{v['default_pr_auc']:.3f}", f"{v['tuned_pr_auc']:.3f}"] for k, v in tun.items()],
      [0.3, 0.2, 0.25, 0.25])
h2("8.1 Calibration")
figure("calibration.png", "Reliability curves on out-of-fold training predictions. The dashed line is perfect "
                          "calibration.", TEXT_W * 0.6)
table([["Version", "Brier", "Log loss", "ECE", "Average predicted", "Actual", "PR-AUC"]] +
      [[k, f"{v['Brier score']:.4f}", f"{v['log loss']:.4f}", f"{v['ECE']:.4f}", pct(v["average predicted"]),
        pct(v["actual rate"]), f"{v['PR-AUC']:.3f}"] for k, v in cal.items()],
      [0.18, 0.12, 0.12, 0.12, 0.17, 0.12, 0.17])
p(N["calibration_note"])
h2("8.2 Cut-offs and call budgets")
p(N["cutoff_note"])
table([["Rule", "Call at or above", "Clients called", "Called who subscribed", "Subscribers reached", "Lift"]] +
      [[k, pct(v["cut-off"]), pct(v["share called"]), pct(v["precision"]), pct(v["recall (capture)"]),
        f"{v['lift']:.2f}"] for k, v in ops.items()], [0.3, 0.13, 0.13, 0.16, 0.16, 0.12])
p("The table shows holdout results; every cut-off was chosen on out-of-fold training predictions.")

# ---------------------------------------------------------------------------
# 9. Results
# ---------------------------------------------------------------------------
h1("9. Results on unseen clients (O4, O5)")
table([["Measure", "Holdout value", "What it means"],
       ["PR-AUC", f"{hold['PR-AUC']:.3f}", f"Ranking quality on the rare subscribers; random calling scores "
                                          f"{hold['actual rate']:.3f}."],
       ["ROC-AUC", f"{hold['ROC-AUC']:.3f}", f"Picks the subscriber over the non-subscriber {pct(hold['ROC-AUC'], 0)} "
                                            "of the time when shown one of each."],
       ["Top 10% / 20% / 30% of scores", f"{pct(cap[1], 0)} / {pct(cap[2], 0)} / {pct(cap[3], 0)}",
        "Share of all subscribers reached by calling that share of the list, best scores first."],
       ["Average predicted vs actual rate", f"{pct(hold['average predicted'])} vs {pct(hold['actual rate'])}",
        "The chances add up to the right total."],
       ["Expected vs actual subscribers", f"{overall['expected']:,.0f} vs {overall['actual']:,.0f}",
        f"95% range {overall['low (95%)']:,.0f} to {overall['high (95%)']:,.0f}."],
       ["Brier score", f"{hold['Brier score']:.3f}", "Average squared gap between chance and outcome (lower is better)."]],
      [0.3, 0.2, 0.5])
figure("holdout_lift.png", "Holdout: actual and predicted subscription rate by score decile (left) and the share of "
                           "subscribers reached as more of the list is called (right).")
table([["Decile", "Clients", "Subscribers", "Actual rate", "Predicted rate", "Lift", "Cumulative capture"]] +
      [[int(r["decile"]), int(r["clients"]), int(r["subscribers"]), pct(r["actual_rate"]), pct(r["predicted_rate"]),
        f"{r['lift']:.2f}", pct(r["cumulative capture"], 0)] for r in lift],
      [0.1, 0.12, 0.14, 0.15, 0.16, 0.1, 0.23])
h2("9.1 Expected against actual subscriptions")
table([["Group", "Clients", "Actual", "Expected", "95% range", "Inside?"]] +
      [[r["group"].replace(": ", " = "), f"{r['clients']:,.0f}", f"{r['actual']:,.0f}", f"{r['expected']:,.0f}",
        f"{r['low (95%)']:,.0f} to {r['high (95%)']:,.0f}", "yes" if r["inside range"] else "no"]
       for r in R["forecast"]], [0.34, 0.12, 0.11, 0.12, 0.19, 0.12])
p(N["forecast_note"])
h2("9.2 Out-of-time stress test")
table([["Measure", "Value"],
       ["Clients tested (training rows from May 2009)", f"{oot['clients tested']:,.0f}"],
       ["Actual subscription rate", pct(oot["actual rate"])],
       ["Average predicted rate", pct(oot["average predicted"])],
       ["PR-AUC (random calling scores the rate)", f"{oot['PR-AUC']:.3f} (random {oot['PR-AUC of random calling']:.3f})"],
       ["ROC-AUC", f"{oot['ROC-AUC']:.3f}"],
       ["Subscribers in the top 20% of scores", pct(oot["capture in top 20%"])]], [0.6, 0.4])
p(N["oot_note"])
story.append(CondPageBreak(10 * cm))
h2("9.3 What the model relies on")
figure("feature_importance.png", "Permutation importance: drop in holdout PR-AUC when each raw column is shuffled.",
       TEXT_W * 0.85)
p(N["importance_note"])

# ---------------------------------------------------------------------------
# 10-11. Insights and recommendations
# ---------------------------------------------------------------------------
h1("10. Insights")
for i in N["insights"]:
    story.append(KeepTogether([Paragraph(f"{i['id']}. {i['headline']} <font color='#5f6b7a'>({i['objective']})</font>",
                                         S["h2"]), Paragraph(i["detail"], S["body"])]))
h1("11. Recommendations")
for r in N["recommendations"]:
    story.append(KeepTogether([
        Paragraph(f"{r['id']}. {r['headline']} <font color='#5f6b7a'>({r['insight']}, {r['objective']})</font>", S["h2"]),
        Paragraph(r["detail"], S["body"]),
        Paragraph(f"<b>Expected effect:</b> {r['effect']}", S["body"])]))

# ---------------------------------------------------------------------------
# 12-13. Limitations and app
# ---------------------------------------------------------------------------
h1("12. Limitations and risks")
bullets(N["limitations"])
h1("13. Using the app (O4, O5)")
p(f'The model is live at <link href="{M["app_url"]}" color="#1f6fb2">{M["app_url"]}</link>. It loads the same saved '
  "pipeline described in this report, so a client is cleaned and scored exactly as in testing.")
bullets(N["app_points"])

# ---------------------------------------------------------------------------
# Appendices
# ---------------------------------------------------------------------------
h1("Appendix A. Glossary")
table([["Term", "Meaning"]] + N["glossary"], [0.3, 0.7])
h1("Appendix B. Cleaning rules")
table([["Column", "Problem", "Rule"]] + [[c["field"], c["problem"], c["rule"]] for c in N["cleaning_rules"]],
      [0.18, 0.4, 0.42])
h1("Appendix C. Metric definitions")
table([["Metric", "Definition"],
       ["Precision", "Subscribers among the clients called / clients called."],
       ["Recall (capture)", "Subscribers among the clients called / all subscribers."],
       ["F1 score", "2 x precision x recall / (precision + recall)."],
       ["Lift", "Subscription rate of a group / overall subscription rate."],
       ["ROC-AUC (area under the receiver operating characteristic curve)",
        "Probability that a random subscriber is scored above a random non-subscriber."],
       ["PR-AUC (area under the precision-recall curve)", "Average precision across all recall levels."],
       ["Brier score", "Mean of (predicted chance - actual outcome) squared."],
       ["ECE (expected calibration error)", "Average gap between predicted and actual rates across ten score bands, "
                                            "weighted by size."],
       ["Expected subscriptions", "Sum of the predicted chances. The 95% range uses the variance sum of p(1 - p)."]],
      [0.32, 0.68])
h1("Appendix D. Data source and licence")
p(SOURCE)
p('Paper: Moro, S., Cortez, P. and Rita, P. (2014). A data-driven approach to predict the success of bank '
  'telemarketing. <i>Decision Support Systems</i>, 62, 22-31. '
  '<link href="https://doi.org/10.1016/j.dss.2014.03.001" color="#1f6fb2">https://doi.org/10.1016/j.dss.2014.03.001</link>')
p('Dataset page: <link href="https://archive.ics.uci.edu/dataset/222/bank+marketing" color="#1f6fb2">'
  'https://archive.ics.uci.edu/dataset/222/bank+marketing</link>')
p("The data is shared under the Creative Commons Attribution 4.0 International licence, which allows reuse with "
  "credit to the creators. The code in the repository is under the MIT licence.")

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=2 * cm,
                        bottomMargin=2 * cm, title="Who Should the Bank Call First?", author="Douglas Boateng")
doc.build(story, onFirstPage=on_cover, onLaterPages=on_page)
print(f"Wrote {OUT}")
