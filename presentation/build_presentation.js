// Builds presentation/Bank_Fixed_Deposit_Prediction.pptx (12 slides).
// Numbers come from notebooks/outputs/results.json (written by the notebook) and
// model/model_metadata.json (written by src.train); charts from notebooks/figures;
// objectives, insights and recommendations from presentation/insights.json, which the PDF
// report (docs/build_report.py) also uses.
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

// Palette: navy dominates, blue matches the notebook charts, orange marks the key number.
const NAVY = "14213D", ORANGE = "E8772E", BLUE = "1F6FB2", INK = "191919", MUTED = "5F6B7A",
      LIGHT = "F3F5F9", WHITE = "FFFFFF", PALE = "CADCFC", GREYBAR = "9C9C9C";
const HEAD = "Cambria", BODY = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.author = "Douglas Boateng";
pres.title = "Who Should the Bank Call First?";
const W = 13.33, M = 0.6;

function titled(title, sub, tag) {
  const s = pres.addSlide();
  s.background = { color: WHITE };
  s.addText(title, { x: M, y: 0.35, w: W - 2 * M - 1.9, h: 0.8, fontFace: HEAD, fontSize: 30, bold: true,
                     color: NAVY, margin: 0, isTextBox: true, fit: "shrink" });
  if (tag) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: W - M - 1.7, y: 0.47, w: 1.7, h: 0.5, fill: { color: LIGHT },
                                                line: { color: LIGHT }, rectRadius: 0.1 });
    s.addText(tag, { x: W - M - 1.7, y: 0.47, w: 1.7, h: 0.5, fontFace: BODY, fontSize: 15, bold: true,
                     color: BLUE, align: "center", valign: "middle", margin: 0, isTextBox: true });
  }
  if (sub) s.addText(sub, { x: M, y: 1.1, w: W - 2 * M, h: 0.45, fontFace: BODY, fontSize: 18,
                            color: MUTED, margin: 0, isTextBox: true });
  s.addText(`${pres.slides.length}`, { x: W - 1.0, y: 7.0, w: 0.5, h: 0.3, fontFace: BODY, fontSize: 12,
                                       color: MUTED, align: "right", margin: 0, isTextBox: true });
  return s;
}

function card(s, x, y, w, h, head, body, accent = BLUE, bodySize = 16, headH = 0.45, headSize = 19) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: LIGHT }, line: { color: LIGHT }, rectRadius: 0.12 });
  s.addText(head, { x: x + 0.25, y: y + 0.18, w: w - 0.5, h: headH, fontFace: HEAD, fontSize: headSize, bold: true,
                    color: accent, valign: "top", margin: 0, isTextBox: true });
  s.addText(body, { x: x + 0.25, y: y + headH + 0.25, w: w - 0.5, h: h - headH - 0.4, fontFace: BODY,
                    fontSize: bodySize, color: INK, valign: "top", margin: 0, isTextBox: true });
}

function stat(s, x, y, w, value, label, color = NAVY, size = 42) {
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
    titleFontFace: HEAD, titleFontSize: 16, titleColor: NAVY, showTitle: true,
  }, extra);
}

function rateChart(s, rows, x, y, w, h, title, avg) {
  // horizontal bars, lowest at the bottom; blue above the average, grey below
  const sorted = [...rows].sort((a, b) => a[1] - b[1]);
  s.addChart(pres.charts.BAR, [{ name: "Subscription rate", labels: sorted.map((r) => r[0]), values: sorted.map((r) => r[1]) }],
    chartStyle({ x, y, w, h, barDir: "bar", title, chartColors: sorted.map((r) => (r[1] > avg ? BLUE : GREYBAR)),
                 showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%", valAxisLabelFormatCode: "0%",
                 valAxisMinVal: 0, valAxisMaxVal: Math.min(1, Math.ceil(sorted[sorted.length - 1][1] * 12) / 10),
                 showLegend: false, barGapWidthPct: 40 }));
}

// 1. Title ----------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addShape(pres.shapes.RECTANGLE, { x: M, y: 1.75, w: 1.2, h: 0.08, fill: { color: ORANGE }, line: { color: ORANGE } });
  s.addText("Who Should the Bank Call First?", { x: M, y: 2.0, w: 12, h: 1.2, fontFace: HEAD, fontSize: 46,
            bold: true, color: WHITE, margin: 0, isTextBox: true });
  s.addText("Predicting which clients will take a fixed deposit before the call is made",
            { x: M, y: 3.25, w: 11.5, h: 0.8, fontFace: BODY, fontSize: 24, color: PALE, margin: 0, isTextBox: true });
  s.addText("Bank Marketing data, University of California, Irvine (UCI) | 45,211 calls, 2008 to 2010 | Python and Streamlit",
            { x: M, y: 5.35, w: 11.5, h: 0.5, fontFace: BODY, fontSize: 17, color: PALE, margin: 0, isTextBox: true });
  s.addText("Douglas Boateng", { x: M, y: 5.95, w: 8, h: 0.45, fontFace: BODY, fontSize: 18, bold: true,
                                 color: ORANGE, margin: 0, isTextBox: true });
  s.addText("Data: Moro, Rita and Cortez (2014), University of California, Irvine (UCI) Machine Learning Repository, doi.org/10.24432/C5K306, CC BY 4.0",
            { x: M, y: 6.75, w: 12, h: 0.35, fontFace: BODY, fontSize: 12, color: PALE, margin: 0, isTextBox: true });
}

// 2. Introduction ------------------------------------------------------------------------------
{
  const s = titled("Introduction: calls are costly, and most say no",
                   "A Portuguese bank sells fixed deposits by phone and wants to call the right clients first");
  stat(s, M, 1.85, 2.9, fmt(R.data.rows), "calls, May 2008 to Nov 2010");
  stat(s, M + 3.1, 1.85, 2.9, pct(R.data.subscription_rate, 1), "of calls ended in a subscription", ORANGE);
  stat(s, M + 6.2, 1.85, 2.9, "7.5 : 1", "no for every yes: a rare outcome");
  stat(s, M + 9.3, 1.85, 2.9, "16", "facts per call; 13 known before calling");
  card(s, M, 4.2, 5.9, 2.55, "The business need", N.deck.intro_need, BLUE, 18);
  card(s, M + 6.2, 4.2, 5.9, 2.55, "The question", N.deck.intro_question, ORANGE, 18);
}

// 3. Objectives with traceability ------------------------------------------------------------------
{
  const s = titled("Objectives, and where each one leads", "Every insight and recommendation traces back to an objective");
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: 16 } });
  const rows = [[hdr("Objective"), hdr("What we set out to do"), hdr("Insights"), hdr("Recommendations")]];
  N.objectives.forEach((o) => {
    rows.push([
      { text: o.id, options: { bold: true, color: BLUE } }, o.short,
      N.insights.filter((i) => i.objective.includes(o.id)).map((i) => i.id).join(", "),
      N.recommendations.filter((r) => r.objective.includes(o.id)).map((r) => r.id).join(", "),
    ]);
  });
  s.addTable(rows, { x: M, y: 1.75, w: W - 2 * M, colW: [1.4, 6.9, 1.8, 2.03], fontFace: BODY, fontSize: 16,
                     color: INK, border: { type: "solid", color: "D5DAE3", pt: 0.75 }, fill: { color: WHITE },
                     rowH: 0.68, valign: "middle", margin: 0.08 });
}

// 4. Key terms ---------------------------------------------------------------------------------
{
  const s = titled("Key terms");
  const cw = 2.85, ch = 2.4, gx = 0.2;
  N.deck.terms.forEach(([h, b], i) => {
    const col = i % 4, row = Math.floor(i / 4);
    card(s, M + col * (cw + gx), 1.45 + row * (ch + 0.3), cw, ch, h, b, row === 0 ? NAVY : BLUE, 17);
  });
}

// 5. Over time ---------------------------------------------------------------------------------------
{
  const s = titled("Fewer calls, far better results over time", "Calls per month (bars) and subscription rate (line)", "O3, O4");
  s.addImage({ path: FIG("calls_and_rate_over_time.png"), x: M, y: 1.7, w: 12.1, h: 3.8,
               altText: "Calls per month and subscription rate, May 2008 to November 2010" });
  const yr = R.data.rate_by_year, calls = R.data.calls_by_year;
  ["2008", "2009", "2010"].forEach((y, i) => {
    stat(s, M + i * 3.0, 5.6, 2.9, pct(yr[y], 1), `${y}: ${fmt(calls[y])} calls`, i === 2 ? ORANGE : NAVY, 34);
  });
  s.addText(N.deck.time_note, { x: M + 9.0, y: 5.6, w: 3.1, h: 1.5, fontFace: BODY, fontSize: 15, color: INK,
                                valign: "top", margin: 0, isTextBox: true });
}

// 6. Who subscribes (O1, O2) --------------------------------------------------------------------------
{
  const s = titled("Savers, students and retirees say yes", `Subscription rate by group; the average is ${pct(R.data.subscription_rate, 1)}`, "O1, O2");
  rateChart(s, N.deck.job_rates, M, 1.7, 6.1, 5.2, "By job", R.data.subscription_rate);
  rateChart(s, N.deck.money_rates, M + 6.3, 1.7, 5.8, 5.2, "By money and loans", R.data.subscription_rate);
}

// 7. How the bank called (O3) ------------------------------------------------------------------------
{
  const s = titled("Past success and the first call matter most", "Subscription rate by earlier-campaign outcome and by calls made in this campaign", "O3");
  rateChart(s, N.deck.prior_rates, M, 1.7, 6.0, 5.2, "By earlier-campaign outcome", R.data.subscription_rate);
  const c = N.deck.call_rates;
  s.addChart(pres.charts.BAR, [{ name: "Subscription rate", labels: c.map((r) => r[0]), values: c.map((r) => r[1]) }],
    chartStyle({ x: M + 6.2, y: 1.7, w: 5.9, h: 5.2, barDir: "col", title: "By calls in this campaign",
                 chartColors: c.map((r) => (r[1] > R.data.subscription_rate ? BLUE : GREYBAR)), showValue: true,
                 dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%", valAxisLabelFormatCode: "0%",
                 valAxisMinVal: 0, showLegend: false, barGapWidthPct: 40 }));
}

// 8. Honest testing and model choice (O4, O5) --------------------------------------------------------------
{
  const s = titled("Only what is known before the call", "Call length and calendar columns left out; grouped, stratified testing", "O4, O5");
  card(s, M, 1.75, 4.1, 2.45, "Call length is leakage", N.deck.leak_note, ORANGE, 16);
  card(s, M, 4.4, 4.1, 2.45, "Month and day left out", N.deck.calendar_note, ORANGE, 16);
  const best = {};
  R.model_comparison.forEach((r) => { if (!best[r.model]) best[r.model] = r; });
  const b = Object.values(best).sort((a, c) => a["PR-AUC"] - c["PR-AUC"]);
  s.addChart(pres.charts.BAR, [{ name: "PR-AUC", labels: b.map((r) => `${r.model} (${r.strategy})`), values: b.map((r) => r["PR-AUC"]) }],
    chartStyle({ x: M + 4.4, y: 1.7, w: 7.7, h: 5.2, barDir: "bar",
                 title: `Cross-validated PR-AUC (orange = chosen; random calling = ${R.split.train_rate.toFixed(3)})`,
                 chartColors: b.map((r) => (r.model === R.final_model.name ? ORANGE : BLUE)), showValue: true,
                 dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", valAxisLabelFormatCode: "0.00",
                 valAxisMinVal: 0, showLegend: false, barGapWidthPct: 40, catAxisLabelFontSize: 13 }));
}

// 9. Results (O4, O5) --------------------------------------------------------------------------------------
{
  const s = titled("Call the top 20%, reach over half the subscribers",
                   `Holdout: ${fmt(R.split.holdout_rows)} clients never seen in training`, "O4, O5");
  const lift = R.lift_table;
  s.addChart(pres.charts.BAR, [
      { name: "Actual rate", labels: lift.map((r) => `${r.decile}`), values: lift.map((r) => r.actual_rate) },
      { name: "Predicted rate", labels: lift.map((r) => `${r.decile}`), values: lift.map((r) => r.predicted_rate) }],
    chartStyle({ x: M, y: 1.7, w: 7.9, h: 5.2, barDir: "col", title: "Subscription rate by score decile (1 = highest scores)",
                 chartColors: [BLUE, "A9C8E8"], showLegend: true, legendPos: "b", legendFontFace: BODY, legendFontSize: 14,
                 valAxisLabelFormatCode: "0%", barGapWidthPct: 40 }));
  stat(s, M + 8.3, 1.8, 3.8, `${pct(cap[2])}`, `of subscribers are in the top 20% of scores (random: 20%)`, ORANGE, 44);
  stat(s, M + 8.3, 3.55, 3.8, `${pct(hold["average predicted"], 1)} vs ${pct(hold["actual rate"], 1)}`, "predicted vs actual subscription rate", NAVY, 34);
  stat(s, M + 8.3, 5.2, 3.8, `${hold["PR-AUC"].toFixed(2)} | ${hold["ROC-AUC"].toFixed(2)}`, `PR-AUC (random ${hold["actual rate"].toFixed(2)}) | ROC-AUC`, NAVY, 34);
}

// 10. Insights -----------------------------------------------------------------------------------------------
{
  const s = titled("Insights");
  const cw = 3.9, ch = 2.6;
  N.insights.slice(0, 6).forEach((ins, i) => {
    const x = M + (i % 3) * (cw + 0.2), y = 1.35 + Math.floor(i / 3) * (ch + 0.3);
    card(s, x, y, cw, ch, `${ins.id}  ${ins.headline}`, `${ins.slide}  (${ins.objective})`, i % 2 ? NAVY : BLUE, 16, 0.95, 18);
  });
}

// 11. Recommendations ---------------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addText("Recommendations", { x: M, y: 0.4, w: 12, h: 0.8, fontFace: HEAD, fontSize: 34, bold: true,
            color: WHITE, margin: 0, isTextBox: true });
  const cw = 3.9, ch = 2.6;
  N.recommendations.slice(0, 6).forEach((r, i) => {
    const x = M + (i % 3) * (cw + 0.2), y = 1.45 + Math.floor(i / 3) * (ch + 0.3);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: ch, fill: { color: "22325A" },
                                                line: { color: "22325A" }, rectRadius: 0.12 });
    s.addText(r.id, { x: x + 0.25, y: y + 0.18, w: 0.8, h: 0.5, fontFace: HEAD, fontSize: 24, bold: true,
                      color: ORANGE, margin: 0, isTextBox: true });
    s.addText(`${r.insight} | ${r.objective}`, { x: x + 1.1, y: y + 0.22, w: cw - 1.35, h: 0.4, fontFace: BODY,
              fontSize: 13, color: PALE, align: "right", margin: 0, isTextBox: true });
    s.addText(r.headline, { x: x + 0.25, y: y + 0.72, w: cw - 0.5, h: 0.75, fontFace: HEAD, fontSize: 17, bold: true,
                            color: WHITE, valign: "top", margin: 0, isTextBox: true });
    s.addText(r.slide, { x: x + 0.25, y: y + 1.45, w: cw - 0.5, h: 1.05, fontFace: BODY, fontSize: 15,
                         color: "D8E2F5", valign: "top", margin: 0, isTextBox: true });
  });
}

// 12. App and next steps (O4, O5) ---------------------------------------------------------------------------------
{
  const s = titled("A live tool for the call centre", "Streamlit app on the single saved pipeline, with light, dark and system themes", "O4, O5");
  card(s, M, 1.8, 3.85, 1.95, "Check a client", "Chance of subscribing, call priority, a suggested action and the main reasons.", NAVY, 16);
  card(s, M + 4.05, 1.8, 3.85, 1.95, "Rank a call list", "Upload a list: sorted by chance, with the subscriptions to expect.", NAVY, 16);
  card(s, M + 8.1, 1.8, 4.03, 1.95, "Set the calling rule", "Call budget, break-even value or a custom cut-off.", NAVY, 16);
  stat(s, M, 4.4, 4.0, pct(oot["capture in top 20%"]), `of later subscribers were in the top 20% when trained on older calls (random: 20%)`, ORANGE, 40);
  s.addText([{ text: "Live app: ", options: { bold: true } }, { text: meta.app_url, options: { hyperlink: { url: meta.app_url } } }],
            { x: M + 4.4, y: 4.4, w: 7.7, h: 0.5, fontFace: BODY, fontSize: 18, color: NAVY, margin: 0, isTextBox: true });
  s.addText(N.deck.next_steps.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < N.deck.next_steps.length - 1 } })),
            { x: M + 4.4, y: 5.0, w: 7.7, h: 1.7, fontFace: BODY, fontSize: 17, color: INK, valign: "top",
              paraSpaceAfter: 4, margin: 0, isTextBox: true });
  s.addText("Data: Moro, S., Rita, P. and Cortez, P. (2014). Bank Marketing. University of California, Irvine (UCI) Machine Learning Repository. https://doi.org/10.24432/C5K306. CC BY 4.0.",
            { x: M, y: 6.75, w: 11.5, h: 0.35, fontFace: BODY, fontSize: 11, color: MUTED, margin: 0, isTextBox: true });
}

pres.writeFile({ fileName: path.join(ROOT, "presentation", "Bank_Fixed_Deposit_Prediction.pptx") })
  .then((f) => console.log("Wrote " + f + " with " + pres.slides.length + " slides"));
