// Builds presentation/Bank_Fixed_Deposit_Prediction.pptx: 13 main slides for any audience,
// then a short technical appendix. Every slide has speaker notes.
// Numbers come from notebooks/outputs/results.json and model/model_metadata.json, charts from
// notebooks/figures, and the wording from presentation/insights.json (also used by the PDF report).
// Usage, from the repository root:  npm install --prefix presentation && node presentation/build_presentation.js

const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const FIG = (name) => path.join(ROOT, "notebooks", "figures", name);
const read = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8"));
const meta = read("model/model_metadata.json");
const R = read("notebooks/outputs/results.json");
const N = read("presentation/insights.json");
const pct = (v, d = 0) => `${(v * 100).toFixed(d)}%`;
const fmt = (v) => Math.round(v).toLocaleString("en-GB");
const hold = R.holdout, oot = R.out_of_time;
const cap = Object.fromEntries(R.lift_table.map((r) => [r.decile, r["cumulative capture"]]));

// Palette: aubergine dominates, plum matches the notebook charts, emerald marks the key number.
const BASE = "2D1B3D", EMERALD = "14805A", PLUM = "7B3F8C", INK = "1E1724", MUTED = "6F6878",
      LIGHT = "F6F1F8", WHITE = "FFFFFF", PALE = "DCCBE5", GREYBAR = "A59DAD", MINT = "7FE0B4", DEEP = "432A55";
const HEAD = "Cambria", BODY = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.author = "Douglas Boateng";
pres.title = "Who Should the Bank Call First?";
const W = 13.33, M = 0.6;

function titled(title, sub, tag, notes) {
  const s = pres.addSlide();
  s.background = { color: WHITE };
  s.addText(title, { x: M, y: 0.35, w: W - 2 * M - 1.9, h: 0.8, fontFace: HEAD, fontSize: 30, bold: true,
                     color: BASE, margin: 0, isTextBox: true, fit: "shrink" });
  if (tag) {
    s.addShape(pres.shapes.RECTANGLE, { x: W - M - 1.7, y: 0.47, w: 1.7, h: 0.5, fill: { color: LIGHT },
                                        line: { color: LIGHT } });
    s.addShape(pres.shapes.RECTANGLE, { x: W - M - 1.7, y: 0.47, w: 0.07, h: 0.5, fill: { color: PLUM }, line: { color: PLUM } });
    s.addText(tag, { x: W - M - 1.7, y: 0.47, w: 1.7, h: 0.5, fontFace: BODY, fontSize: 15, bold: true,
                     color: PLUM, align: "center", valign: "middle", margin: 0, isTextBox: true });
  }
  if (sub) s.addText(sub, { x: M, y: 1.1, w: W - 2 * M, h: 0.45, fontFace: BODY, fontSize: 18,
                            color: MUTED, margin: 0, isTextBox: true });
  s.addText(`${pres.slides.length}`, { x: W - 1.0, y: 7.0, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 12,
                                       color: MUTED, align: "right", margin: 0, isTextBox: true });
  if (notes) s.addNotes(notes);
  return s;
}

function card(s, x, y, w, h, head, body, accent = PLUM, bodySize = 16, headH = 0.45, headSize = 19) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: LIGHT }, line: { color: LIGHT } });
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h: 0.07, fill: { color: accent }, line: { color: accent } });
  s.addText(head, { x: x + 0.25, y: y + 0.18, w: w - 0.5, h: headH, fontFace: HEAD, fontSize: headSize, bold: true,
                    color: accent, valign: "top", margin: 0, isTextBox: true });
  s.addText(body, { x: x + 0.25, y: y + headH + 0.25, w: w - 0.5, h: h - headH - 0.4, fontFace: BODY,
                    fontSize: bodySize, color: INK, valign: "top", margin: 0, isTextBox: true });
}

function stat(s, x, y, w, value, label, color = BASE, size = 42) {
  s.addText(value, { x, y, w, h: 0.85, fontFace: HEAD, fontSize: size, bold: true, color, margin: 0, isTextBox: true });
  s.addText(label, { x, y: y + 0.88, w, h: 0.8, fontFace: BODY, fontSize: 16, color: MUTED, valign: "top",
                     margin: 0, isTextBox: true });
}

function chartStyle(extra = {}) {
  return Object.assign({
    catAxisLabelColor: "404040", valAxisLabelColor: "707070", catAxisLabelFontFace: BODY,
    valAxisLabelFontFace: BODY, catAxisLabelFontSize: 14, valAxisLabelFontSize: 12,
    dataLabelFontFace: BODY, dataLabelFontSize: 13, dataLabelColor: INK,
    valGridLine: { color: "E6E6E6", size: 0.75 }, catGridLine: { style: "none" },
    titleFontFace: HEAD, titleFontSize: 16, titleColor: BASE, showTitle: true,
  }, extra);
}

function rateChart(s, rows, x, y, w, h, title, avg) {
  // horizontal bars, lowest at the bottom; plum above the average, grey below
  const sorted = [...rows].sort((a, b) => a[1] - b[1]);
  s.addChart(pres.charts.BAR, [{ name: "Subscription rate", labels: sorted.map((r) => r[0]), values: sorted.map((r) => r[1]) }],
    chartStyle({ x, y, w, h, barDir: "bar", title, chartColors: sorted.map((r) => (r[1] > avg ? PLUM : GREYBAR)),
                 showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%", valAxisLabelFormatCode: "0%",
                 valAxisMinVal: 0, valAxisMaxVal: Math.min(1, Math.ceil(sorted[sorted.length - 1][1] * 12) / 10),
                 showLegend: false, barGapWidthPct: 40 }));
}

const ops = R.holdout_operating, fc = R.forecast[0], T = N.technical;
const top20 = ops["Top 20% of the list"];

// 1. Title ----------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { color: BASE };
  s.addShape(pres.shapes.RIGHT_TRIANGLE, { x: W - 2.6, y: 0, w: 2.6, h: 2.6, fill: { color: PLUM }, line: { color: PLUM },
                                           flipH: true, flipV: true });
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 7.3, w: W, h: 0.2, fill: { color: EMERALD }, line: { color: EMERALD } });
  s.addShape(pres.shapes.RECTANGLE, { x: M, y: 1.75, w: 1.2, h: 0.08, fill: { color: EMERALD }, line: { color: EMERALD } });
  s.addText("Who Should the Bank Call First?", { x: M, y: 2.0, w: 12, h: 1.2, fontFace: HEAD, fontSize: 46,
            bold: true, color: WHITE, margin: 0, isTextBox: true });
  s.addText("Predicting which clients will take a fixed deposit before the call is made",
            { x: M, y: 3.25, w: 11.5, h: 0.8, fontFace: BODY, fontSize: 24, color: PALE, margin: 0, isTextBox: true });
  s.addText(`Bank Marketing data, University of California, Irvine (UCI) | ${fmt(R.data.rows)} calls, 2008 to 2010`,
            { x: M, y: 5.35, w: 11.5, h: 0.5, fontFace: BODY, fontSize: 17, color: PALE, margin: 0, isTextBox: true });
  s.addText("Douglas Boateng", { x: M, y: 5.95, w: 8, h: 0.45, fontFace: BODY, fontSize: 18, bold: true,
                                 color: MINT, margin: 0, isTextBox: true });
  s.addText("Data: Moro, Rita and Cortez (2014), University of California, Irvine (UCI) Machine Learning Repository, doi.org/10.24432/C5K306, CC BY 4.0",
            { x: M, y: 6.75, w: 12, h: 0.35, fontFace: BODY, fontSize: 12, color: PALE, margin: 0, isTextBox: true });
  s.addNotes("This talk is about one question: before the bank picks up the phone, can it tell which clients are likely to take a fixed deposit? A fixed deposit is money locked away for a set period at an agreed rate; in Portugal, the UK and Australia it is called a term deposit, and in the USA a time deposit or CD.");
}

// 2. The problem ------------------------------------------------------------------------------
{
  const s = titled("Calls are costly, and most clients say no",
                   "A Portuguese bank sells fixed deposits by phone and wants to call the right clients first", null,
                   `Of ${fmt(R.data.rows)} calls, only ${pct(R.data.subscription_rate, 1)} ended in a deposit. That is about seven or eight no answers for every yes, so most staff time goes on clients who were never going to subscribe.`);
  stat(s, M, 1.85, 2.9, fmt(R.data.rows), "calls, May 2008 to Nov 2010");
  stat(s, M + 3.1, 1.85, 2.9, pct(R.data.subscription_rate, 1), "of calls ended in a fixed deposit", EMERALD);
  stat(s, M + 6.2, 1.85, 2.9, "7.5 : 1", "no answers for every yes");
  stat(s, M + 9.3, 1.85, 2.9, "13", "facts per client known before calling");
  card(s, M, 4.2, 5.9, 2.55, "What the bank needs", N.deck.intro_need, PLUM, 18);
  card(s, M + 6.2, 4.2, 5.9, 2.55, "The question", N.deck.intro_question, EMERALD, 18);
}

// 3. Objectives --------------------------------------------------------------------------------
{
  const s = titled("What the project set out to do", null, null,
                   "Five objectives. The first three are about understanding who says yes. The last two are about building something the call centre can use.");
  N.objectives.forEach((o, i) => {
    const y = 1.45 + i * 1.08;
    s.addShape(pres.shapes.RECTANGLE, { x: M, y: y + 0.08, w: 0.7, h: 0.7, fill: { color: i < 3 ? PLUM : EMERALD },
                                   line: { color: i < 3 ? PLUM : EMERALD } });
    s.addText(`${i + 1}`, { x: M, y: y + 0.08, w: 0.7, h: 0.7, fontFace: HEAD, fontSize: 22, bold: true, color: WHITE,
                            align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(o, { x: M + 1.0, y, w: W - 2 * M - 1.0, h: 0.86, fontFace: BODY, fontSize: 20, color: INK,
                   valign: "middle", margin: 0, isTextBox: true });
  });
}

// 4. The answer in one slide ----------------------------------------------------------------------
{
  const s = titled("The short answer: yes, and it pays to rank the list", null, null,
                   `If you remember one slide, make it this one. Calling the top 20% of a scored list reaches about half of all subscribers. ${pct(top20.precision)} of those calls end in a yes, against ${pct(hold["actual rate"])} when calling at random. And the model's expected total was close to what really happened.`);
  stat(s, M, 1.6, 3.9, pct(cap[2]), "of subscribers sit in the top 20% of a scored list", EMERALD, 54);
  stat(s, M + 4.15, 1.6, 3.9, `${top20.lift.toFixed(1)}x`, "more subscribers per call than calling at random", BASE, 54);
  stat(s, M + 8.3, 1.6, 3.9, `${fmt(fc.expected)}`, `subscriptions expected on test clients, against ${fmt(fc.actual)} real`, BASE, 54);
  card(s, M, 4.3, W - 2 * M, 2.4, "What this means for the call centre",
       "Score every call list before the campaign and work from the top. Call past subscribers first, stop at about five calls per client, and compare expected with real subscriptions after each campaign.", PLUM, 20);
}

// 5. Over time ---------------------------------------------------------------------------------------
{
  const s = titled("Fewer calls, far better results over time", "Calls per month (bars) and subscription rate (line)", null,
                   "In 2008 the bank made thousands of calls a month and about 5% worked. By 2010 it made a few hundred and about half worked. This data cannot say why, so treat it as a pattern, not a cause. It matters because the model must cope with campaigns that look different from the past.");
  s.addImage({ path: FIG("calls_and_rate_over_time.png"), x: M, y: 1.7, w: 12.1, h: 3.8,
               altText: "Calls per month and subscription rate, May 2008 to November 2010" });
  const yr = R.data.rate_by_year, calls = R.data.calls_by_year;
  ["2008", "2009", "2010"].forEach((y, i) => {
    stat(s, M + i * 3.0, 5.6, 2.9, pct(yr[y], 1), `${y}: ${fmt(calls[y])} calls`, i === 2 ? EMERALD : BASE, 34);
  });
}

// 6. Who subscribes ----------------------------------------------------------------------------------
{
  const s = titled("Savers, students and retirees say yes most", `Subscription rate by group; plum bars are above the ${pct(R.data.subscription_rate, 1)} average`, null,
                   `${N.findings[0].text} ${N.findings[1].text}`);
  rateChart(s, N.deck.job_rates, M, 1.7, 6.1, 5.2, "By job", R.data.subscription_rate);
  rateChart(s, N.deck.money_rates, M + 6.3, 1.7, 5.8, 5.2, "By money and loans", R.data.subscription_rate);
}

// 7. Past success and the first call -------------------------------------------------------------------
{
  const s = titled("Past success and the first call matter most", "Subscription rate by earlier-campaign outcome and by calls made in this campaign", null,
                   `${N.findings[2].text} ${N.findings[3].text}`);
  rateChart(s, N.deck.prior_rates, M, 1.7, 6.0, 5.2, "By earlier-campaign outcome", R.data.subscription_rate);
  const c = N.deck.call_rates;
  s.addChart(pres.charts.BAR, [{ name: "Subscription rate", labels: c.map((r) => r[0]), values: c.map((r) => r[1]) }],
    chartStyle({ x: M + 6.2, y: 1.7, w: 5.9, h: 5.2, barDir: "col", title: "By calls in this campaign",
                 chartColors: c.map((r) => (r[1] > R.data.subscription_rate ? PLUM : GREYBAR)), showValue: true,
                 dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%", valAxisLabelFormatCode: "0%",
                 valAxisMinVal: 0, showLegend: false, barGapWidthPct: 40 }));
}

// 8. A fair test ---------------------------------------------------------------------------------------
{
  const s = titled("Tested the way it will be used", "Three rules kept the results honest", null,
                   "First, the model only sees what the bank knows before dialling: call length would make it look brilliant in testing and useless in practice. Second, 552 clients have an exact twin; twins always stay together, so the test never shows the model a copy of a client it trained on. Third, 9,042 clients were locked away and used once, at the very end.");
  card(s, M, 1.8, 3.85, 4.9, "Only facts known before the call", N.deck.leak_note, EMERALD, 18, 0.95);
  card(s, M + 4.05, 1.8, 3.85, 4.9, "Identical clients kept together",
       `${fmt(R.split.twin_clients)} clients have an identical twin. Twins always sit on the same side of a split, so the model is never tested on a copy of a client it learned from.`, BASE, 18, 0.95);
  card(s, M + 8.1, 1.8, 4.03, 4.9, "A final test on unseen clients",
       `${fmt(R.split.holdout_rows)} clients (20%) were set aside at the start and used once, at the very end. Every choice before that used the other ${fmt(R.split.train_rows)} only.`, PLUM, 18, 0.95);
}

// 9. Results ----------------------------------------------------------------------------------------------
{
  const s = titled("Call the top 20%, reach over half the subscribers",
                   `Test clients: ${fmt(R.split.holdout_rows)} clients the model never saw`, null,
                   `Each bar is a tenth of the list, sorted by the model's chance. The first tenth subscribed at ${pct(R.lift_table[0].actual_rate)}, almost four times the average, and the last tenth at ${pct(R.lift_table[9].actual_rate)}. The light bars show the model's own prediction for each tenth, which sits close to reality.`);
  const lift = R.lift_table;
  s.addChart(pres.charts.BAR, [
      { name: "Real rate", labels: lift.map((r) => `${r.decile}`), values: lift.map((r) => r.actual_rate) },
      { name: "Predicted rate", labels: lift.map((r) => `${r.decile}`), values: lift.map((r) => r.predicted_rate) }],
    chartStyle({ x: M, y: 1.7, w: 7.9, h: 5.2, barDir: "col", title: "Subscription rate by tenth of the list (1 = highest chances)",
                 chartColors: [PLUM, "C9A8D6"], showLegend: true, legendPos: "b", legendFontFace: BODY, legendFontSize: 14,
                 valAxisLabelFormatCode: "0%", barGapWidthPct: 40 }));
  stat(s, M + 8.3, 1.8, 3.8, pct(cap[2]), "of subscribers are in the top 20% (random calling: 20%)", EMERALD, 44);
  stat(s, M + 8.3, 3.55, 3.8, pct(cap[3]), "are in the top 30%", BASE, 40);
  stat(s, M + 8.3, 5.2, 3.8, `${pct(hold["average predicted"], 1)} vs ${pct(hold["actual rate"], 1)}`, "predicted against real subscription rate", BASE, 32);
}

// 10. Calling rules ---------------------------------------------------------------------------------------
{
  const s = titled("Pick the calling rule that fits the budget", "What each rule achieved on the test clients", null,
                   "The bank does not need to understand the model to use it: it picks a rule. A fixed share of the list suits a fixed team. The break-even rule calls everyone whose chance beats the cost of the call; the example assumes a deposit earns 50 euros and a call costs 5. The usual 50% rule looks precise but misses most subscribers.");
  const names = { "Top 10% of the list": "Call the top 10%", "Top 20% of the list": "Call the top 20%",
                  "Top 30% of the list": "Call the top 30%", "Break-even (deposit worth 10 calls)": "Call when it pays (10%+ chance)",
                  "Default 0.5": "Call only at 50%+ chance" };
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: BASE }, fontSize: 17 } });
  const rows = [[hdr("Rule"), hdr("Share of list called"), hdr("Of those called, said yes"), hdr("Subscribers reached")]];
  Object.entries(names).forEach(([k, label]) => {
    const r = ops[k];
    const hi = k === "Top 20% of the list";
    const o = hi ? { bold: true, color: EMERALD } : {};
    rows.push([{ text: label, options: o }, { text: pct(r["share called"]), options: o },
               { text: pct(r.precision), options: o }, { text: pct(r["recall (capture)"]), options: o }]);
  });
  s.addTable(rows, { x: M, y: 1.8, w: W - 2 * M, colW: [4.4, 2.5, 2.6, 2.63], fontFace: BODY, fontSize: 18,
                     color: INK, border: { type: "solid", color: "E3D9E8", pt: 0.75 }, fill: { color: WHITE },
                     rowH: 0.62, valign: "middle", margin: 0.1 });
  s.addText(`Calling at random: ${pct(hold["actual rate"])} say yes, and calling 20% of the list reaches 20% of the subscribers.`,
            { x: M, y: 6.0, w: W - 2 * M, h: 0.5, fontFace: BODY, fontSize: 16, color: MUTED, margin: 0, isTextBox: true });
}

// 11. Recommendations ---------------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { color: BASE };
  s.addText("Recommendations", { x: M, y: 0.4, w: 12, h: 0.8, fontFace: HEAD, fontSize: 34, bold: true,
            color: WHITE, margin: 0, isTextBox: true });
  const cw = 3.9, ch = 2.6;
  N.recommendations.slice(0, 6).forEach((r, i) => {
    const x = M + (i % 3) * (cw + 0.2), y = 1.45 + Math.floor(i / 3) * (ch + 0.3);
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: cw, h: ch, fill: { color: DEEP }, line: { color: DEEP } });
    s.addShape(pres.shapes.RECTANGLE, { x, y: y + ch - 0.07, w: cw, h: 0.07, fill: { color: EMERALD }, line: { color: EMERALD } });
    s.addText(`${i + 1}`, { x: x + 0.25, y: y + 0.2, w: 0.6, h: 0.6, fontFace: HEAD, fontSize: 28, bold: true,
                            color: MINT, margin: 0, isTextBox: true });
    s.addText(r.title, { x: x + 0.85, y: y + 0.2, w: cw - 1.1, h: 0.9, fontFace: HEAD, fontSize: 18, bold: true,
                         color: WHITE, valign: "top", margin: 0, isTextBox: true });
    s.addText(r.short, { x: x + 0.25, y: y + 1.2, w: cw - 0.5, h: 1.25, fontFace: BODY, fontSize: 16,
                         color: "E6D8EE", valign: "top", margin: 0, isTextBox: true });
  });
  s.addNotes(N.recommendations.map((r, i) => `${i + 1}. ${r.title}. ${r.text}`).join("\n"));
}

// 12. App ------------------------------------------------------------------------------------------------
{
  const s = titled("A live tool for the call centre", "Built on the same saved model, open in any browser", null,
                   "Demo the app here if there is time: check one client, then load the sample list and change the calling rule in the side panel. The side panel slides out when the mouse reaches the left edge; on a phone, tap the arrow at the top left.");
  card(s, M, 1.8, 3.85, 2.2, "Check a client", "Enter a client's details: the chance of saying yes, a call priority and the main reasons.", BASE, 17);
  card(s, M + 4.05, 1.8, 3.85, 2.2, "Rank a call list", "Upload a list: sorted by chance, with the subscriptions to expect and a download.", BASE, 17);
  card(s, M + 8.1, 1.8, 4.03, 2.2, "Choose who to call", "A set number of calls, call whenever it pays, or your own minimum chance.", BASE, 17);
  s.addText([{ text: "Live app: ", options: { bold: true } }, { text: meta.app_url, options: { hyperlink: { url: meta.app_url } } }],
            { x: M, y: 4.5, w: W - 2 * M, h: 0.6, fontFace: BODY, fontSize: 22, color: BASE, margin: 0, isTextBox: true });
  s.addText([{ text: "Code, notebook and report: ", options: { bold: true } }, { text: meta.repo_url, options: { hyperlink: { url: meta.repo_url } } }],
            { x: M, y: 5.2, w: W - 2 * M, h: 0.6, fontFace: BODY, fontSize: 18, color: BASE, margin: 0, isTextBox: true });
}

// 13. Limitations and next steps --------------------------------------------------------------------------------
{
  const s = titled("What to keep in mind", null, null,
                   "The biggest caution: the model orders clients well even when times change, but its totals do not adjust on their own. That is why the bank should compare expected and real results after every campaign.");
  s.addText(N.limitations.slice(0, 4).map((t, i, a) => ({ text: t, options: { bullet: true, breakLine: i < a.length - 1 } })),
            { x: M, y: 1.45, w: 7.2, h: 5.3, fontFace: BODY, fontSize: 17, color: INK, valign: "top",
              paraSpaceAfter: 10, margin: 0, isTextBox: true });
  card(s, M + 7.6, 1.45, 4.53, 5.3, "Next steps",
       N.deck.next_steps.map((t, i) => `${i + 1}. ${t}`).join("\n\n"), EMERALD, 18);
}

// Appendix ----------------------------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { color: BASE };
  s.addText("Technical appendix", { x: M, y: 2.8, w: 12, h: 1.0, fontFace: HEAD, fontSize: 40, bold: true,
            color: WHITE, margin: 0, isTextBox: true });
  s.addText("For questions on method: model choice, tuning, calibration, later calls and what the model relies on",
            { x: M, y: 3.8, w: 12, h: 0.6, fontFace: BODY, fontSize: 20, color: PALE, margin: 0, isTextBox: true });
  s.addNotes("These slides are for technical questions. Skip them in a business presentation.");
}
{
  const s = titled("Two very different models, then tuning", "Cross-validated PR-AUC, 5 grouped folds on the training data", "Appendix",
                   T.model_note + " " + T.tuning_note);
  const cmp = R.model_comparison;
  s.addChart(pres.charts.BAR, [{ name: "PR-AUC", labels: [...cmp.map((r) => r.model), "XGBoost tuned"],
                                 values: [...cmp.map((r) => r["PR-AUC"]), R.tuning.tuned_pr_auc] }],
    chartStyle({ x: M, y: 1.7, w: 7.2, h: 4.9, barDir: "bar", title: `PR-AUC (random calling = ${R.split.train_rate.toFixed(3)})`,
                 chartColors: [GREYBAR, PLUM, EMERALD], showValue: true, dataLabelPosition: "outEnd",
                 dataLabelFormatCode: "0.000", valAxisLabelFormatCode: "0.00", valAxisMinVal: 0, valAxisMaxVal: 0.5,
                 showLegend: false, barGapWidthPct: 40 }));
  const p = R.tuning.params;
  card(s, M + 7.5, 1.8, 4.63, 4.8, "Tuned XGBoost settings",
       `${p.n_estimators} trees, ${p.max_depth} levels deep\nEach tree sees ${pct(p.colsample_bytree)} of the columns\nreg_lambda ${p.reg_lambda}\n\nNo rebalancing: the order of clients is what matters, and rebalancing would push every chance up.`, BASE, 16);
}
{
  const s = titled("The chances match reality", "Out-of-fold training predictions, ten equal groups", "Appendix",
                   T.calibration_note + " " + T.forecast_note);
  s.addImage({ path: FIG("calibration.png"), x: M, y: 1.65, w: 5.4, h: 4.95, altText: "Reliability curve" });
  stat(s, M + 6.2, 1.9, 5.8, `${pct(R.calibration["average predicted"], 2)} vs ${pct(R.calibration["actual rate"], 2)}`, "average chance against real rate (training, out of fold)", BASE, 36);
  stat(s, M + 6.2, 3.7, 5.8, `${fmt(fc.expected)} vs ${fmt(fc.actual)}`, `expected against real subscriptions on test clients (95% range ${fmt(fc["low (95%)"])} to ${fmt(fc["high (95%)"])})`, EMERALD, 36);
}
{
  const s = titled("Later calls: the order holds, the total does not", "Trained on calls before May 2009, tested on later calls", "Appendix",
                   T.oot_note + " " + T.calendar_note);
  stat(s, M, 1.9, 3.8, `${oot["PR-AUC"].toFixed(3)}`, `PR-AUC on later calls (random calling: ${oot["PR-AUC of random calling"].toFixed(3)})`, BASE, 40);
  stat(s, M + 4.15, 1.9, 3.8, `${pct(oot["average predicted"])} vs ${pct(oot["actual rate"])}`, "predicted against real rate on later calls", EMERALD, 40);
  stat(s, M + 8.3, 1.9, 3.8, pct(oot["rate in top 20%"]), "subscribed in the top 20% of later calls", BASE, 40);
  const cc = R.calendar_check;
  card(s, M, 4.3, W - 2 * M, 2.3, "Month and day left out",
       `Adding the month and day of the call: PR-AUC ${cc["with month and day"]["PR-AUC"].toFixed(3)} on later calls, against ${cc["without month and day"]["PR-AUC"].toFixed(3)} without them. Everyone on a list is called in the same month, so the month mostly records the campaign wave.`, PLUM, 18);
}
{
  const s = titled("What the model relies on", "Drop in PR-AUC on test clients when one column is shuffled", "Appendix", T.importance_note);
  s.addImage({ path: FIG("feature_importance.png"), x: M, y: 1.65, w: 8.6, h: 4.7, altText: "Permutation importance" });
  card(s, M + 8.9, 1.75, 3.23, 4.6, "In short", "The earlier campaign comes first, then the contact type, age and the housing loan. Job and education add little once age and balance are known.", BASE, 16);
}
{
  const s = titled("Key terms", null, "Appendix", "Definitions for the terms used in the talk and the appendix.");
  const cw = 2.85, ch = 2.4, gx = 0.2;
  N.deck.terms.forEach(([h, b], i) => {
    const col = i % 4, row = Math.floor(i / 4);
    card(s, M + col * (cw + gx), 1.45 + row * (ch + 0.3), cw, ch, h, b, row === 0 ? BASE : PLUM, 17);
  });
}

pres.writeFile({ fileName: path.join(ROOT, "presentation", "Bank_Fixed_Deposit_Prediction.pptx") })
  .then((f) => console.log("Wrote " + f + " with " + pres.slides.length + " slides"));
