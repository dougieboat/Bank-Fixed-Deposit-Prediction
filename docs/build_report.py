"""Builds docs/Bank_Fixed_Deposit_Report.pdf, the project report.

The main part is written for managers and the call-centre team; the technical appendix
holds the detail for analysts. Numbers come from notebooks/outputs/results.json and
model/model_metadata.json, charts from notebooks/figures, and the wording from
presentation/insights.json, which the slide deck also uses.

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

# this project's palette: aubergine base, plum accent, emerald highlight, warm grey, pale lilac
BASE, PLUM, EMERALD, GREY, LIGHT = (colors.HexColor(c) for c in ("#2d1b3d", "#7b3f8c", "#14805a", "#6f6878", "#f6f1f8"))
PAGE_W, PAGE_H = A4
MARGIN = 2.2 * cm
TEXT_W = PAGE_W - 2 * MARGIN

base = getSampleStyleSheet()
S = {
    "body": ParagraphStyle("body", parent=base["BodyText"], fontName="Helvetica", fontSize=11, leading=16, spaceAfter=8),
    "bullet": ParagraphStyle("bullet", parent=base["BodyText"], fontName="Helvetica", fontSize=11, leading=16,
                             leftIndent=14, bulletIndent=2, spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, leading=23, textColor=BASE, spaceBefore=6,
                         spaceAfter=10, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13.5, leading=18, textColor=PLUM, spaceBefore=10,
                         spaceAfter=6, keepWithNext=1),
    "caption": ParagraphStyle("caption", fontName="Helvetica-Oblique", fontSize=9.5, leading=13, textColor=GREY,
                              spaceBefore=3, spaceAfter=12),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9.5, leading=12.5),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=9.5, leading=12.5, textColor=colors.white),
    "callout": ParagraphStyle("callout", fontName="Helvetica", fontSize=11, leading=16, backColor=LIGHT,
                              borderPadding=(8, 10, 8, 10), spaceBefore=6, spaceAfter=14, leftIndent=4, rightIndent=4),
    "tile_value": ParagraphStyle("tile_value", fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=BASE),
    "tile_label": ParagraphStyle("tile_label", fontName="Helvetica", fontSize=9.5, leading=12.5, textColor=GREY),
    "card_title": ParagraphStyle("card_title", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=BASE,
                                 spaceAfter=3),
    "card_body": ParagraphStyle("card_body", fontName="Helvetica", fontSize=10.5, leading=14.5, spaceAfter=3),
    "card_effect": ParagraphStyle("card_effect", fontName="Helvetica-Oblique", fontSize=10, leading=13.5,
                                  textColor=PLUM),
    "number": ParagraphStyle("number", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=EMERALD,
                             alignment=1),
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=28, leading=34, textColor=colors.white),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=14, leading=20,
                               textColor=colors.HexColor("#dccbe5")),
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


def h1(text, new_page=True):
    story.append(PageBreak() if new_page else CondPageBreak(9 * cm))
    story.append(Paragraph(text, S["h1"]))


def h2(text):
    story.append(CondPageBreak(6 * cm))      # no heading stranded at the foot of a page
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
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e3d9e8")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT])]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), BASE))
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


def tiles(items):
    """A row of stat tiles: big number on top, short label below."""
    cells = [[Paragraph(value, S["tile_value"]), Spacer(1, 3), Paragraph(label, S["tile_label"])] for value, label in items]
    t = Table([cells], colWidths=[TEXT_W / len(items)] * len(items))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LINEBEFORE", (1, 0), (-1, -1), 4, colors.white),
                           ("LINEBELOW", (0, 0), (-1, -1), 3, PLUM),
                           ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
    story.extend([t, Spacer(1, 12)])


def cards(items):
    """Numbered recommendation cards."""
    for n, r in enumerate(items, 1):
        body = [Paragraph(r["title"], S["card_title"]), Paragraph(r["text"], S["card_body"]),
                Paragraph(f"Expected effect: {r['effect']}", S["card_effect"])]
        t = Table([[Paragraph(str(n), S["number"]), body]], colWidths=[1.3 * cm, TEXT_W - 1.3 * cm])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LINEABOVE", (0, 0), (-1, 0), 2.5, EMERALD),
                               ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
        story.append(KeepTogether([t, Spacer(1, 8)]))


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(PLUM)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN, 1.55 * cm, PAGE_W - MARGIN, 1.55 * cm)
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(GREY)
    canvas.drawString(MARGIN, 1.2 * cm, "Bank fixed deposit prediction: who to call first")
    canvas.drawRightString(PAGE_W - MARGIN, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def on_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(BASE)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    canvas.setFillColor(PLUM)
    corner = canvas.beginPath()
    corner.moveTo(PAGE_W, PAGE_H)
    corner.lineTo(PAGE_W - 7 * cm, PAGE_H)
    corner.lineTo(PAGE_W, PAGE_H - 7 * cm)
    corner.close()
    canvas.drawPath(corner, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor("#4a2f5c"))
    for row in range(14):
        for col in range(8):
            canvas.circle(PAGE_W - 1.5 * cm - col * 0.6 * cm, 3 * cm + row * 0.6 * cm, 0.05 * cm, fill=1, stroke=0)
    canvas.setFillColor(EMERALD)
    canvas.rect(0, 0, PAGE_W, 1.1 * cm, fill=1, stroke=0)
    canvas.rect(MARGIN, PAGE_H - 6.7 * cm, 3 * cm, 0.18 * cm, fill=1, stroke=0)
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Shared numbers
# ---------------------------------------------------------------------------
data, split, hold, oot = R["data"], R["split"], R["holdout"], R["out_of_time"]
lift = R["lift_table"]
cap = {r["decile"]: r["cumulative capture"] for r in lift}
ops = R["holdout_operating"]
fc = R["forecast"][0]
T = N["technical"]
SOURCE = ('Moro, S., Rita, P. and Cortez, P. (2014). <i>Bank Marketing</i> [Dataset]. University of California, Irvine (UCI) '
          'Machine Learning Repository. <link href="https://doi.org/10.24432/C5K306" color="#7b3f8c">'
          'https://doi.org/10.24432/C5K306</link>. Licensed under '
          '<link href="https://creativecommons.org/licenses/by/4.0/" color="#7b3f8c">CC BY 4.0</link>.')
RULE_NAMES = {"Top 10% of the list": "Call the top 10% of the list",
              "Top 20% of the list": "Call the top 20% of the list",
              "Top 30% of the list": "Call the top 30% of the list",
              "Break-even (deposit worth 10 calls)": "Call when the call pays for itself (chance of 10% or more)",
              "Default 0.5": "Call only when the chance is 50% or more"}

# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------
story += [Spacer(1, 5.2 * cm),
          Paragraph("Who Should the Bank Call First?", S["title"]), Spacer(1, 6),
          Paragraph("Predicting which clients will take a fixed deposit before the call is made, so the same call "
                    "centre team brings in more deposits", S["subtitle"]),
          Spacer(1, 6.5 * cm),
          Paragraph("Project report", S["subtitle"]),
          Paragraph("Douglas Boateng", S["subtitle"]),
          Paragraph(date.today().strftime("%B %Y"), S["subtitle"]),
          Spacer(1, 14),
          Paragraph(f'Live app: <link href="{M["app_url"]}" color="#7fe0b4">{M["app_url"]}</link>', S["subtitle"]),
          Paragraph(f'Code and notebook: <link href="{M["repo_url"]}" color="#7fe0b4">{M["repo_url"]}</link>',
                    S["subtitle"])]

# ---------------------------------------------------------------------------
# At a glance
# ---------------------------------------------------------------------------
story.append(PageBreak())
story.append(Paragraph("At a glance", S["h1"]))
story.append(Paragraph(N["headline"], S["callout"]))
tiles([(f"{data['rows']:,}", "phone calls, May 2008 to November 2010"),
       (pct(data["subscription_rate"]), "of calls ended in a fixed deposit"),
       (pct(cap[2], 0), "of subscribers sit in the top 20% of a scored list"),
       (f"{fc['expected']:,.0f}", f"subscriptions expected by the model, against {fc['actual']:,.0f} really made")])
for para in N["summary"]:
    p(para)
p("<b>Recommendations</b>")
bullets([f"<b>{r['title']}.</b> {r['short']}" for r in N["recommendations"]])

story.append(PageBreak())
story.append(Paragraph("Contents", S["h1"]))
bullets(["At a glance", "1. Why this matters", "2. What the project set out to do", "3. The data in brief", "4. What the analysis found",
         "5. How well the model works", "6. Recommendations", "7. Limitations", "8. Using the app",
         "Technical appendix: cleaning, missing values, what the model may use, how it was tested, model choice "
         "and tuning, calibration, full results, what the model relies on, glossary, metric definitions and the "
         "data source"])

# ---------------------------------------------------------------------------
# Main part
# ---------------------------------------------------------------------------
h1("1. Why this matters")
for para in N["introduction"]:
    p(para)

h1("2. What the project set out to do")
p("The project had five objectives:")
for n, o in enumerate(N["objectives"], 1):
    story.append(Paragraph(o, S["bullet"], bulletText=f"{n}."))
story.append(Spacer(1, 8))
story.append(Spacer(1, 10))
h1("3. The data in brief", new_page=False)
table([["Item", "Detail"],
       ["Dataset", "Bank Marketing, University of California, Irvine (UCI) Machine Learning Repository (dataset 222), "
                   "full version"],
       ["Size", f"{data['rows']:,} phone calls, one per client, from May 2008 to November 2010"],
       ["What the bank knows per call", "Client details (age, job, marital status, education), money (balance, loans, "
                                 "credit default), how and when the client was contacted, and earlier campaigns"],
       ["Outcome", f"Did the client take a fixed deposit? {pct(data['subscription_rate'])} did"],
       ["Source", SOURCE]], [0.25, 0.75])

h1("4. What the analysis found")
for n, f in enumerate(N["findings"], 1):
    h2(f"{n}. {f['title']}")
    p(f["text"])
    if f.get("figure"):
        figure(f["figure"], f["caption"], max_h=11 * cm)

h1("5. How well the model works")
p(f"The model was tested on {split['holdout_rows']:,} clients it had never seen. Each client got a chance of "
  "subscribing, the list was sorted from the highest chance down, and each calling rule was checked for what it would "
  "have achieved:")
rules = [k for k in RULE_NAMES if k in ops]
table([["Calling rule", "Share of the list called", "Of those called, said yes", "Subscribers reached",
        "Times better than random"]] +
      [[RULE_NAMES[k], pct(ops[k]["share called"], 0), pct(ops[k]["precision"], 0),
        pct(ops[k]["recall (capture)"], 0), f"{ops[k]['lift']:.1f}"] for k in rules],
      [0.36, 0.16, 0.16, 0.16, 0.16])
p(f"Calling at random, {pct(hold['actual rate'])} of the people called say yes. Calling the top 20% of a scored "
  f"list, {pct(ops['Top 20% of the list']['precision'], 0)} do, and those calls reach "
  f"{pct(ops['Top 20% of the list']['recall (capture)'], 0)} of all subscribers. The rule that waits for a 50% "
  "chance looks precise but reaches very few subscribers, so it does not suit a call centre.")
h2("Can the totals be trusted?")
p(f"Adding up every client's chance gives the number of subscriptions to expect. For the test clients that was "
  f"{fc['expected']:,.0f}, against {fc['actual']:,.0f} real subscriptions (a 95% range of "
  f"{fc['low (95%)']:,.0f} to {fc['high (95%)']:,.0f}). The totals can help with planning, with one warning: "
  "when the whole market shifts, the totals shift too (finding 6), so they must be checked after each campaign.")

h1("6. Recommendations")
cards(N["recommendations"])

h1("7. Limitations")
bullets(N["limitations"])

story.append(Spacer(1, 10))
h1("8. Using the app", new_page=False)
p(f'The model is live at <link href="{M["app_url"]}" color="#7b3f8c">{M["app_url"]}</link>. It uses the same '
  "saved model described in this report, so a client is cleaned and scored exactly as in testing.")
bullets(N["app_points"])

# ---------------------------------------------------------------------------
# Technical appendix
# ---------------------------------------------------------------------------
h1("Technical appendix")
p("This part is for readers who want the method behind the results. The notebook in the repository has every step "
  "and its code.")
h2("A. How the data was cleaned")
for para in T["cleaning_notes"]:
    p(para)
table([["Column", "Problem", "Rule"]] + [[c["field"], c["problem"], c["rule"]] for c in T["cleaning_rules"]],
      [0.18, 0.4, 0.42])
figure("histograms_before_after.png", "The same histograms before (grey) and after (plum) cleaning.", max_h=15 * cm)
h2("B. Missing values")
table([["Column", "Missing", "Rate if missing", "Rate if present", "Decision"]] + T["missing_table"],
      [0.18, 0.12, 0.15, 0.15, 0.4])
for para in T["missing_notes"]:
    p(para)
h2("C. What the model may use")
p("A model used <b>before</b> a call can only use what is known before the call.")
figure("rate_by_call_length.png", "Subscription rate by call length. Call length is only known after the call.",
       TEXT_W * 0.7)
p(T["duration_note"])
p(T["time_note"])
cc = R["calendar_check"]
table([["Inputs (trained before May 2009, tested on later calls)", "PR-AUC", "ROC-AUC"]] +
      [[k, f"{v['PR-AUC']:.3f}", f"{v['ROC-AUC']:.3f}"] for k, v in cc.items()], [0.6, 0.2, 0.2])
p(T["calendar_note"])
h2("D. How the model was tested")
bullets(T["validation_points"])
h2("E. Model choice and tuning")
figure("model_comparison.png", "Cross-validated PR-AUC of the two models (5 grouped folds, training data). Error bars "
                               "show one standard deviation across folds; the dashed line is random calling.",
       max_h=6 * cm)
table([["Model", "CV PR-AUC", "PR-AUC SD", "CV ROC-AUC"]] +
      [[r["model"], f"{r['PR-AUC']:.3f}", f"{r['PR-AUC SD']:.3f}", f"{r['ROC-AUC']:.3f}"] for r in R["model_comparison"]],
      [0.4, 0.2, 0.2, 0.2])
p(T["model_note"])
tun = R["tuning"]
table([["Setting", "Value"]] + [[k, str(v)] for k, v in tun["params"].items()] +
      [["PR-AUC before tuning", f"{tun['default_pr_auc']:.3f}"], ["PR-AUC after tuning", f"{tun['tuned_pr_auc']:.3f}"]],
      [0.5, 0.5])
p(T["tuning_note"])
h2("F. Calibration")
figure("calibration.png", "Reliability curve on out-of-fold training predictions. The dashed line is perfect "
                          "calibration.", TEXT_W * 0.55)
p(T["calibration_note"])
h2("G. Full results on the test clients")
table([["Measure", "Value"],
       ["PR-AUC (random calling scores the subscription rate)", f"{hold['PR-AUC']:.3f} (random {hold['actual rate']:.3f})"],
       ["ROC-AUC (0.5 is random)", f"{hold['ROC-AUC']:.3f}"],
       ["Brier score", f"{hold['Brier score']:.3f}"],
       ["Average predicted against real rate", f"{pct(hold['average predicted'])} against {pct(hold['actual rate'])}"]],
      [0.6, 0.4])
p(T["cutoff_note"])
table([["Rule", "Cut-off", "Called", "Precision", "Capture", "Lift"]] +
      [[k, pct(v["cut-off"]), pct(v["share called"]), pct(v["precision"]), pct(v["recall (capture)"]),
        f"{v['lift']:.2f}"] for k, v in ops.items()], [0.36, 0.12, 0.12, 0.14, 0.14, 0.12])
table([["Decile", "Clients", "Subscribers", "Real rate", "Predicted rate", "Lift", "Cumulative capture"]] +
      [[int(r["decile"]), int(r["clients"]), int(r["subscribers"]), pct(r["actual_rate"]), pct(r["predicted_rate"]),
        f"{r['lift']:.2f}", pct(r["cumulative capture"], 0)] for r in lift],
      [0.1, 0.12, 0.14, 0.15, 0.16, 0.1, 0.23])
p(T["forecast_note"])
table([["Out-of-time test (trained before May 2009)", "Value"],
       ["Clients tested", f"{oot['clients tested']:,.0f}"],
       ["Real against predicted rate", f"{pct(oot['actual rate'], 0)} against {pct(oot['average predicted'], 0)}"],
       ["PR-AUC (random calling)", f"{oot['PR-AUC']:.3f} ({oot['PR-AUC of random calling']:.3f})"],
       ["ROC-AUC", f"{oot['ROC-AUC']:.3f}"],
       ["Subscribers in the top 20% of scores", pct(oot["capture in top 20%"])]], [0.6, 0.4])
p(T["oot_note"])
h2("H. What the model relies on")
figure("feature_importance.png", "Permutation importance: drop in PR-AUC on the test clients when each column is "
                                 "shuffled.", TEXT_W * 0.8)
p(T["importance_note"])
h2("I. Glossary")
table([["Term", "Meaning"]] + N["glossary"], [0.3, 0.7])
h2("J. Metric definitions")
table([["Metric", "Definition"],
       ["Precision", "Subscribers among the clients called / clients called."],
       ["Recall (capture)", "Subscribers among the clients called / all subscribers."],
       ["Lift", "Subscription rate of a group / overall subscription rate."],
       ["ROC-AUC (area under the receiver operating characteristic curve)",
        "Probability that a random subscriber is scored above a random non-subscriber."],
       ["PR-AUC (area under the precision-recall curve)", "Average precision across all recall levels."],
       ["Brier score", "Mean of (predicted chance - real outcome) squared."],
       ["Expected subscriptions", "Sum of the predicted chances. The 95% range uses the variance sum of p(1 - p)."]],
      [0.32, 0.68])
h2("K. Data source and licence")
p(SOURCE)
p('Paper: Moro, S., Cortez, P. and Rita, P. (2014). A data-driven approach to predict the success of bank '
  'telemarketing. <i>Decision Support Systems</i>, 62, 22-31. '
  '<link href="https://doi.org/10.1016/j.dss.2014.03.001" color="#7b3f8c">https://doi.org/10.1016/j.dss.2014.03.001</link>')
p("The data is shared under the Creative Commons Attribution 4.0 International licence, which allows reuse with "
  "credit to the creators. The code in the repository is under the MIT licence.")

doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=2 * cm,
                        bottomMargin=2 * cm, title="Who Should the Bank Call First?", author="Douglas Boateng")
doc.build(story, onFirstPage=on_cover, onLaterPages=on_page)
print(f"Wrote {OUT}")
