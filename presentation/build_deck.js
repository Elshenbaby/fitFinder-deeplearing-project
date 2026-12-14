// FitFinder presentation: node build_deck.js [results.json]
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require(fs.existsSync(path.join(__dirname, "apply_theme.js")) ? path.join(__dirname, "apply_theme.js")
  : "/root/.claude/skills/synced/b77b2bf9-f0ba-4877-b2c8-63ce6cba23e7_9a78703a-88c8-4ed9-bea3-e444aea863ea/pptx/scripts/apply_theme.js");

const RES = process.argv[2] && fs.existsSync(process.argv[2]) ? JSON.parse(fs.readFileSync(process.argv[2])) : null;
const OUT = "FitFinder - Presentation.pptx";
const IMG = f => path.join(__dirname, "img", f);

// Dark deck in the app's own palette. dk1 = page background, lt1 = cream text.
const THEME = {
  name: "FitFinder Dark", headFontFace: "Arial", bodyFontFace: "Calibri",
  colors: { dk1: "141210", lt1: "F3EBDD", dk2: "201C19", lt2: "A39C90",
            accent1: "E8693A", accent2: "F0B35A", accent3: "7FB685", accent4: "6E9FD8", accent5: "3A342E", accent6: "C9C2B6",
            hlink: "E8693A", folHlink: "A39C90" },
};
const H = THEME.colors;

async function icon(name, color) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(fa[name], { color: "#" + color, size: 256 }));
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
  pres.title = "FitFinder: hire by meaning, not keywords";
  pres.author = "Mohamed Ayman Amin El-Shenbaby";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const BG = C.text1, CREAM = C.background1, CARD = C.text2, MUTED = C.background2, ORANGE = C.accent1,
        AMBER = C.accent2, GREEN = C.accent3, BLUE = C.accent4, LINE = C.accent5;

  pres.defineSlideMaster({
    title: "COVER", background: { color: H.dk1 },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.25, w: 6.4, h: 2.4, fontSize: 44, bold: true,
      color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } }],
  });
  pres.defineSlideMaster({
    title: "CONTENT", background: { color: H.dk1 },
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: 0.5, y: 0.3, w: 7.5, h: 0.25, fontSize: 10, bold: true,
        color: C.accent1, charSpacing: 2, margin: 0, valign: "middle" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.55, w: 9.0, h: 0.7, fontSize: 30, bold: true,
        color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: 9.15, y: 5.22, w: 0.5, h: 0.25, fontSize: 9, color: C.background2, align: "right" },
  });

  let n = 0;
  const content = (section, kicker, title) => {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
    n += 1;
    s.addText(kicker.toUpperCase(), { placeholder: "kicker" });
    s.addText(title, { placeholder: "title" });
    return s;
  };
  const T = (s, t, o) => s.addText(t, { isTextBox: true, fontSize: 14, color: CREAM, valign: "top", margin: 0, ...o });
  const card = (s, x, y, w, h, fill = CARD, name = "card", line = LINE) =>
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: fill }, line: { color: line, width: 0.75 }, objectName: name });
  const ring = (s, x, y, d, label, sub) => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: BG }, line: { color: ORANGE, width: 2.25 }, objectName: "ring-" + label });
    T(s, label, { x, y: y + d * 0.25, w: d, h: d * 0.32, fontSize: Math.round(d * 13), bold: true, align: "center", valign: "middle" });
    if (sub) T(s, sub, { x, y: y + d * 0.58, w: d, h: d * 0.2, fontSize: Math.max(7, Math.round(d * 5.5)), align: "center", color: MUTED, valign: "middle" });
  };
  const badge = async (s, name, x, y, d = 0.5, fill = ORANGE, fg = "141210") => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill } });
    s.addImage({ data: await icon(name, fg), x: x + d * 0.26, y: y + d * 0.26, w: d * 0.48, h: d * 0.48 });
  };
  const shot = (s, file, x, y, w, name) => {
    const h = w / 1.6;
    card(s, x - 0.06, y - 0.06, w + 0.12, h + 0.12, CARD, "frame-" + name);
    s.addImage({ path: IMG(file), x, y, w, h, altText: name });
  };
  const arrow = (s, x1, y1, x2, y2) => s.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1,
    line: { color: H.lt2, width: 1.25, endArrowType: "triangle" } });

  // ================================================================ 1 cover
  pres.addSection({ title: "Why" });
  let s = pres.addSlide({ masterName: "COVER", sectionTitle: "Why" });
  s.addText([{ text: "Hire by meaning,", options: { breakLine: true } }, { text: "not keywords.", options: { color: C.accent1 } }], { placeholder: "title" });
  T(s, "FitFinder: semantic CV-to-job matching with a fine-tuned sentence transformer",
    { x: 0.6, y: 3.8, w: 6.4, h: 0.5, fontSize: 16, color: CREAM });
  T(s, "Mohamed Ayman Amin El-Shenbaby  ·  AI Engineering, Faculty of Engineering, Tanta University  ·  Deep Learning project",
    { x: 0.6, y: 4.85, w: 8.8, h: 0.3, fontSize: 11, color: MUTED });
  ring(s, 7.55, 1.45, 1.75, "0.533", "COSINE");
  T(s, "a fit score the model computes,\nshown as is", { x: 7.25, y: 3.35, w: 2.35, h: 0.6, fontSize: 11, color: MUTED, align: "center" });
  s.addNotes("Good morning. My project is FitFinder: it matches CVs to jobs by meaning instead of by keywords. A transformer model reads every CV and every job description, turns each into 384 numbers, and ranks candidates by how close those numbers are. I fine-tuned the model on labelled CV-job pairs and built a working web platform on top of it, which I'll demo at the end.");

  // ================================================================ 2 problem
  s = content("Why", "The problem", "Keyword filters count words, not meaning");
  T(s, "Applicant-tracking systems rank a CV by the words it shares with the job. They miss good candidates who describe a skill differently, and they reward anyone who pastes the job's buzzwords.",
    { x: 0.5, y: 1.45, w: 3.9, h: 1.6, fontSize: 14, color: MUTED });
  const quote = (x, y, k, q) => { card(s, x, y, 2.4, 1.35, CARD, "quote-" + k);
    T(s, k, { x: x + 0.2, y: y + 0.15, w: 2.0, h: 0.25, fontSize: 9, bold: true, color: MUTED, charSpacing: 1 });
    T(s, q, { x: x + 0.2, y: y + 0.42, w: 2.0, h: 0.85, fontSize: 12 }); };
  quote(4.7, 1.45, "THE JOB SAYS", "“Backend Python developer to build and maintain web APIs.”");
  quote(7.2, 1.45, "THE CV SAYS", "“Built REST services in Django and Flask for an online shop; deployed with Docker.”");
  card(s, 4.7, 2.95, 2.4, 1.75, CARD, "stat-keywords");
  T(s, "KEYWORD OVERLAP", { x: 4.9, y: 3.1, w: 2.0, h: 0.25, fontSize: 9, bold: true, color: MUTED, charSpacing: 1 });
  T(s, "0", { x: 4.9, y: 3.35, w: 2.0, h: 0.9, fontSize: 54, bold: true, color: MUTED });
  T(s, "shared words", { x: 4.9, y: 4.3, w: 2.0, h: 0.3, fontSize: 11, color: MUTED });
  card(s, 7.2, 2.95, 2.4, 1.75, CARD, "stat-fit", ORANGE);
  T(s, "FITFINDER FIT SCORE", { x: 7.4, y: 3.1, w: 2.0, h: 0.25, fontSize: 9, bold: true, color: MUTED, charSpacing: 1 });
  T(s, "0.533", { x: 7.4, y: 3.35, w: 2.0, h: 0.9, fontSize: 48, bold: true, color: ORANGE });
  T(s, "cosine similarity, computed live", { x: 7.4, y: 4.3, w: 2.1, h: 0.3, fontSize: 11, color: MUTED });
  card(s, 0.5, 3.35, 3.9, 1.35, CARD, "cost");
  T(s, [{ text: "Hundreds of CVs per opening", options: { bold: true, breakLine: true } },
        { text: "Screening by hand takes about a minute per CV; keyword filters are fast but blind to meaning.", options: { color: MUTED, fontSize: 12 } }],
    { x: 0.7, y: 3.5, w: 3.5, h: 1.1, fontSize: 14 });
  s.addNotes("Here is the problem in one example, taken live from my app. The job asks for a backend Python developer to build web APIs. The CV says the person built REST services in Django and Flask. They share zero words, so a keyword filter scores this CV at zero. My model gives it 0.533, a clear match, because it understands that Django and Flask REST services are backend Python APIs. Keyword filters also have the opposite problem: anyone who pastes the job's buzzwords gets a high score.");

  // ================================================================ 3 value
  s = content("Why", "Value proposition", "A ranked, explained shortlist in milliseconds");
  const cols = [
    ["FaUserTie", "For recruiters", ["Post a job: the whole talent pool is ranked instantly", "Matched and missing skills next to every score", "Pipeline: shortlist → interview → offer"]],
    ["FaUserGraduate", "For candidates", ["Every open job sorted by how well it fits the CV", "“Skills to add” for the best-fit jobs", "Apply in one click, follow each status"]],
    ["FaBuilding", "For the organisation", ["Consistent first-round screening at any volume", "Explainable, honest scores (no invented %)", "Runs locally: CVs never leave the machine"]],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.5 + i * 3.05;
    card(s, x, 1.45, 2.85, 3.25, CARD, "value-" + i, i === 0 ? ORANGE : LINE);
    await badge(s, cols[i][0], x + 0.25, 1.68);
    T(s, cols[i][1], { x: x + 0.25, y: 2.3, w: 2.4, h: 0.4, fontSize: 17, bold: true });
    T(s, cols[i][2].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < 2 } })),
      { x: x + 0.25, y: 2.8, w: 2.45, h: 1.8, fontSize: 12, color: MUTED, paraSpaceAfter: 6 });
  }
  T(s, "Decision support, not a decision: FitFinder orders and explains, a person makes every hiring call.",
    { x: 0.5, y: 4.85, w: 9, h: 0.3, fontSize: 12, italic: true, color: ORANGE });
  s.addNotes("The value is for both sides of hiring. Recruiters get the whole talent pool ranked the moment they post a job, with the matched and missing skills that explain each score. Candidates see every open job sorted by fit and which skills to add. For the organisation it means consistent, explainable screening, and everything runs locally, so CVs never leave the machine. It's decision support: the model orders and explains, a person decides.");

  // ================================================================ 4 product
  s = content("Why", "The product", "Post a job, get the whole pool ranked");
  shot(s, "shortlist.jpg", 0.5, 1.4, 5.6, "Recruiter shortlist for a job");
  const calls = [["Fit score ring", "the cosine similarity between the job's and the CV's vectors, 3 decimals"],
                 ["Green skills", "in the job and found in the CV"],
                 ["Orange skills", "in the job but missing from the CV"],
                 ["Top N + category filter", "rank 5 to 50 CVs, filter by job family"]];
  for (let i = 0; i < 4; i++) {
    const y = 1.4 + i * 0.88;
    s.addShape(pres.shapes.OVAL, { x: 6.45, y, w: 0.36, h: 0.36, fill: { color: ORANGE }, line: { color: ORANGE } });
    T(s, String(i + 1), { x: 6.45, y: y + 0.05, w: 0.36, h: 0.26, fontSize: 12, bold: true, align: "center", color: BG });
    T(s, [{ text: calls[i][0], options: { bold: true, breakLine: true } }, { text: calls[i][1], options: { color: MUTED, fontSize: 11 } }],
      { x: 6.95, y, w: 2.6, h: 0.8, fontSize: 13 });
  }
  T(s, "Live from the prototype: Junior Talent Acquisition Specialist, ranked against 2,483 CVs.",
    { x: 0.5, y: 5.0, w: 6, h: 0.3, fontSize: 10, color: MUTED });
  s.addNotes("This is the recruiter's view in my prototype. For this HR job, all 2,483 CVs were ranked before the page loaded. Each candidate has a fit-score ring, which is the raw cosine similarity. Green chips are skills the job asks for that the CV has; orange chips are skills it asks for that the CV is missing. The recruiter can show the top 5 to 50 and filter by category.");

  // ================================================================ 5 how it works
  pres.addSection({ title: "How" });
  s = content("How", "How it works", "Four steps, one matrix product");
  const steps = [["FaBroom", "Clean", "Remove e-mails, phones, URLs; split words glued together by PDF scraping"],
                 ["FaCut", "Chunk", "The model reads 256 tokens at a time, so CVs are cut into 180-word chunks (up to 8)"],
                 ["FaBrain", "Embed", "Each chunk → 384 numbers; chunk vectors averaged and scaled to length 1"],
                 ["FaSortAmountDown", "Rank", "Fit = cosine similarity with every stored CV: one matrix product + sort"]];
  for (let i = 0; i < 4; i++) {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.45, 2.1, 2.2, CARD, "step-" + steps[i][1]);
    await badge(s, steps[i][0], x + 0.2, 1.65, 0.48);
    T(s, `0${i + 1}`, { x: x + 1.4, y: 1.7, w: 0.5, h: 0.35, fontSize: 14, bold: true, color: MUTED, align: "right" });
    T(s, steps[i][1], { x: x + 0.2, y: 2.25, w: 1.75, h: 0.35, fontSize: 16, bold: true });
    T(s, steps[i][2], { x: x + 0.2, y: 2.65, w: 1.75, h: 0.95, fontSize: 11, color: MUTED });
    if (i < 3) arrow(s, x + 2.12, 2.55, x + 2.28, 2.55);
  }
  card(s, 0.5, 3.85, 9.0, 1.15, CARD, "formula", ORANGE);
  T(s, "fit(job, CV) = ê(job) · ê(CV) = cos θ", { x: 0.75, y: 4.05, w: 4.4, h: 0.45, fontSize: 18, bold: true, color: ORANGE, fontFace: "Cambria" });
  T(s, "Both vectors have length 1, so their dot product is the cosine of the angle between them: 1 = same direction, 0 = unrelated. Every CV is embedded once, offline; a search embeds only the new text.",
    { x: 5.3, y: 3.98, w: 4.05, h: 0.95, fontSize: 11, color: MUTED });
  s.addNotes("The pipeline has four steps. Clean: remove personal data and fix words glued together when CVs were scraped. Chunk: the model can only read 256 tokens, so long CVs are cut into 180-word pieces. Embed: each chunk becomes 384 numbers; I average them and scale the result to length 1. Rank: because every vector has length 1, the dot product is the cosine similarity. All CVs are embedded once in advance, so ranking the whole pool for a new job is a single matrix multiplication.");

  // ================================================================ 6 the model
  s = content("How", "The AI model", "all-MiniLM-L6-v2: small, fast, strong");
  const flow = [["CV or job text", "raw string"], ["WordPiece tokens", "≤ 256 per chunk"], ["6 transformer layers", "12-head self-attention"],
                ["Mean pooling", "average of token vectors"], ["384-d vector", "L2-normalised"]];
  for (let i = 0; i < 5; i++) {
    const y = 1.4 + i * 0.75, hl = i === 2 || i === 4;
    card(s, 0.5, y, 3.4, 0.58, hl ? CARD : BG, "flow-" + i, hl ? ORANGE : LINE);
    T(s, [{ text: flow[i][0], options: { bold: true } }, { text: "   " + flow[i][1], options: { color: MUTED, fontSize: 11 } }],
      { x: 0.7, y: y + 0.15, w: 3.1, h: 0.3, fontSize: 13 });
    if (i < 4) arrow(s, 2.2, y + 0.58, 2.2, y + 0.75);
  }
  const spec = [["Architecture", "MiniLM: BERT-style transformer encoder, distilled from a larger model"],
                ["Layers / hidden size", "6 layers · 384 dimensions · 12 attention heads"],
                ["Parameters", "≈ 22.7 million (≈ 90 MB on disk)"],
                ["Max input", "256 tokens per pass (hence chunking)"],
                ["Pre-training", "contrastive learning on 1B+ sentence pairs by the sentence-transformers team"],
                ["Why this model", "fast on a laptop CPU/MPS, trains in minutes on a free T4, strong for its size"]];
  s.addTable(spec.map((r, i) => [{ text: r[0], options: { bold: true, color: H.lt1, fill: { color: i % 2 ? H.dk1 : H.dk2 } } },
                                 { text: r[1], options: { color: H.lt2, fill: { color: i % 2 ? H.dk1 : H.dk2 } } }]),
    { x: 4.2, y: 1.4, w: 5.3, colW: [1.55, 3.75], fontSize: 11, rowH: 0.56, border: { type: "solid", pt: 0.5, color: H.accent5 }, valign: "middle" });
  s.addNotes("The model is all-MiniLM-L6-v2, from the sentence-transformers library. Text is split into WordPiece tokens, then passes through 6 transformer layers. In each layer, self-attention lets every token look at every other token, so the model understands words in context. The token vectors are averaged (mean pooling) into one 384-number vector and scaled to length 1. It has about 22.7 million parameters, small enough to run fast on my laptop and train in minutes on a free GPU, and it was pre-trained on over a billion sentence pairs to put similar meanings close together.");

  // ================================================================ 7 three models
  s = content("How", "Models compared", "Three models of increasing power, one test");
  const ms = [["M1", "TF-IDF + cosine", "Keyword baseline", "Weights each word by how rare it is; only shared words count. What classic ATS filters do."],
              ["M2", "MiniLM, pretrained", "Meaning, zero training", "Off-the-shelf sentence embeddings. Understands synonyms and paraphrases, but not what recruiters mean by “fit”."],
              ["M3", "MiniLM, fine-tuned", "Meaning + recruitment fit", "Same network trained on our labelled CV-job pairs. The main model."]];
  for (let i = 0; i < 3; i++) {
    const x = 0.5 + i * 3.05, main = i === 2;
    card(s, x, 1.45, 2.85, 3.35, main ? ORANGE : CARD, "model-" + ms[i][0], main ? ORANGE : LINE);
    const fg = main ? BG : CREAM, sub = main ? BG : MUTED;
    T(s, ms[i][0], { x: x + 0.25, y: 1.6, w: 2.3, h: 0.65, fontSize: 36, bold: true, color: main ? BG : ORANGE });
    T(s, ms[i][1], { x: x + 0.25, y: 2.3, w: 2.4, h: 0.4, fontSize: 17, bold: true, color: fg });
    T(s, ms[i][2], { x: x + 0.25, y: 2.7, w: 2.4, h: 0.35, fontSize: 12, italic: true, color: sub });
    T(s, ms[i][3], { x: x + 0.25, y: 3.15, w: 2.4, h: 1.5, fontSize: 12, color: fg });
  }
  T(s, "All three are scored on the same held-out test jobs, so each step's gain is measurable.",
    { x: 0.5, y: 4.95, w: 9, h: 0.3, fontSize: 12, italic: true, color: MUTED });
  s.addNotes("To prove the deep learning adds value, I compare three models on exactly the same test jobs. M1 is TF-IDF, the keyword baseline. M2 is the pretrained MiniLM with no training: it understands meaning in general. M3 is the same MiniLM fine-tuned on our labelled pairs, so it learns what fit means in recruitment.");

  // ================================================================ 8 fine-tuning
  s = content("How", "Training", "Fine-tuning pulls good fits together");
  card(s, 0.5, 1.4, 4.3, 3.6, CARD, "bi-encoder");
  T(s, "Bi-encoder (shared weights)", { x: 0.7, y: 1.52, w: 3.9, h: 0.3, fontSize: 13, bold: true });
  const mini = (x, y, w, t, hl) => { card(s, x, y, w, 0.42, hl ? ORANGE : BG, "bi-" + t, hl ? ORANGE : LINE);
    T(s, t, { x, y: y + 0.09, w, h: 0.26, fontSize: 11, align: "center", bold: !!hl, color: hl ? BG : CREAM }); };
  mini(0.75, 1.95, 1.75, "Job text"); mini(2.8, 1.95, 1.75, "CV text");
  mini(0.75, 2.65, 1.75, "MiniLM"); mini(2.8, 2.65, 1.75, "MiniLM (same)");
  mini(0.75, 3.35, 1.75, "vector u"); mini(2.8, 3.35, 1.75, "vector v");
  for (const x of [1.62, 3.67]) { arrow(s, x, 2.37, x, 2.65); arrow(s, x, 3.07, x, 3.35); }
  mini(1.4, 4.2, 2.5, "score = cos(u, v)", true);
  arrow(s, 1.62, 3.77, 2.0, 4.2); arrow(s, 3.67, 3.77, 3.3, 4.2);
  s.addTable([[{ text: "Label", options: { bold: true, color: H.lt1, fill: { color: H.dk2 } } }, { text: "Target", options: { bold: true, color: H.lt1, fill: { color: H.dk2 } } }],
              [{ text: "Good Fit", options: { color: H.accent3 } }, "1.0"], [{ text: "Potential Fit", options: { color: H.accent2 } }, "0.5"], [{ text: "No Fit", options: { color: H.accent1 } }, "0.0"]],
    { x: 5.1, y: 1.4, w: 2.0, colW: [1.3, 0.7], fontSize: 11, color: H.lt2, rowH: 0.3, border: { type: "solid", pt: 0.5, color: H.accent5 } });
  card(s, 7.3, 1.4, 2.2, 1.2, CARD, "loss", ORANGE);
  T(s, "CosineSimilarityLoss", { x: 7.45, y: 1.5, w: 1.95, h: 0.3, fontSize: 11, bold: true, color: ORANGE });
  T(s, "L = mean( (cos(u, v) − target)² )", { x: 7.45, y: 1.85, w: 1.95, h: 0.6, fontSize: 12, fontFace: "Cambria" });
  const hp = [["Training pairs", "≈ 5,300 (split by job)"], ["Epochs", "3"], ["Batch size", "16"], ["Learning rate", "2e-5, 10% warm-up"],
              ["Precision", "fp16 on GPU"], ["Hardware", "Colab T4 or Apple MPS"]];
  s.addTable(hp.map((r, i) => [{ text: r[0], options: { bold: true, color: H.lt1, fill: { color: i % 2 ? H.dk1 : H.dk2 } } },
                               { text: r[1], options: { color: H.lt2, fill: { color: i % 2 ? H.dk1 : H.dk2 } } }]),
    { x: 5.1, y: 2.8, w: 4.4, colW: [1.6, 2.8], fontSize: 11, rowH: 0.36, border: { type: "solid", pt: 0.5, color: H.accent5 } });
  s.addNotes("Fine-tuning uses a bi-encoder: the job and the CV go through the same network separately and give two vectors, u and v. Each label becomes a target: Good Fit 1, Potential 0.5, No Fit 0. The loss is the squared difference between the cosine score and the target, so back-propagation pulls good pairs together and pushes bad pairs apart: contrastive learning. I train for 3 epochs, batch 16, learning rate 2e-5 with warm-up, on about 5,300 training pairs.");

  // ================================================================ 9 data
  s = content("How", "Data", "8,000 labelled pairs, 2,483 CVs");
  const stat = (x, y, big, small) => { card(s, x, y, 2.05, 1.05, CARD, "stat-" + big);
    T(s, big, { x: x + 0.18, y: y + 0.1, w: 1.8, h: 0.5, fontSize: 26, bold: true, color: ORANGE });
    T(s, small, { x: x + 0.18, y: y + 0.6, w: 1.8, h: 0.4, fontSize: 10, color: MUTED }); };
  stat(0.5, 1.4, "6,241", "training pairs (official split)"); stat(2.7, 1.4, "1,759", "test pairs: 71 jobs never seen in training");
  stat(0.5, 2.6, "2,483", "CVs in the search pool, 24 categories"); stat(2.7, 2.6, "351", "unique job descriptions in the dataset");
  card(s, 0.5, 3.8, 4.25, 1.2, CARD, "cleaning");
  T(s, [{ text: "Cleaning & leakage control", options: { bold: true, breakLine: true } },
        { text: "PII removed, glued words split. Split by job (GroupShuffleSplit): no test or validation job is seen in training.", options: { color: MUTED, fontSize: 11 } }],
    { x: 0.7, y: 3.92, w: 3.9, h: 1.0, fontSize: 13 });
  s.addChart(pres.charts.BAR, [{ name: "Pairs", labels: ["No Fit", "Potential Fit", "Good Fit"], values: [4000, 2000, 2000] }], {
    x: 5.0, y: 1.35, w: 4.5, h: 3.65, barDir: "col", chartColors: [H.accent1, H.accent2, H.accent3], varyColors: true,
    showTitle: true, title: "Labels: half of all pairs are No Fit", titleFontSize: 13, titleColor: H.lt1, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: H.lt1, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "#,##0",
    catAxisLabelColor: H.lt2, catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 11, valAxisHidden: true,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, catAxisLineShow: false,
  });
  s.addNotes("I use two public datasets. The fit dataset has 8,000 CV-job pairs labelled No, Potential or Good Fit: 6,241 to train, 1,759 to test, and the 71 test jobs never appear in training. Half the pairs are No Fit, which is why I report macro-F1 and not accuracy. The second dataset gives 2,483 real CVs in 24 categories, the pool the app searches. I remove personal data, fix glued words, and split by job to avoid leakage.");

  // ================================================================ 10 evaluation
  s = content("How", "Evaluation", "Judged as a ranker and as a classifier");
  const mets = [["nDCG@10", "Main metric. Quality of the top 10 for a job; Good Fit counts double"],
                ["P@5", "Share of Good Fits among the top 5"],
                ["MRR", "1 / position of the first Good Fit"],
                ["Macro-F1", "No / Potential / Good label accuracy, each class counted equally"],
                ["ROC-AUC", "How well the score separates fits from No Fit"],
                ["Stuffing test", "Paste the job's skills into bad CVs: how far does the score move?"]];
  for (let i = 0; i < 6; i++) {
    const col = i % 2, row = Math.floor(i / 2), x = 0.5 + col * 4.6, y = 1.45 + row * 1.15;
    card(s, x, y, 4.4, 0.98, CARD, "metric-" + i, i === 0 ? ORANGE : LINE);
    T(s, mets[i][0], { x: x + 0.22, y: y + 0.14, w: 1.55, h: 0.7, fontSize: 17, bold: true, color: ORANGE, valign: "middle" });
    T(s, mets[i][1], { x: x + 1.8, y: y + 0.14, w: 2.45, h: 0.7, fontSize: 11, color: MUTED, valign: "middle" });
  }
  T(s, "Ranking metrics are averaged over test jobs; label thresholds are tuned on validation only.",
    { x: 0.5, y: 4.95, w: 9, h: 0.3, fontSize: 11, italic: true, color: MUTED });
  s.addNotes("A recruiter cares about the top of the list, so the main metrics are ranking metrics computed per test job: nDCG@10 is the main one, plus precision at 5 and MRR. I also turn the score into a label with thresholds tuned on validation and report macro-F1 and ROC-AUC. Finally, a robustness test: I paste the job's skills into bad CVs and measure how far each model is fooled.");

  // ================================================================ 11 results
  pres.addSection({ title: "Results" });
  s = content("Results", "Results", RES && RES.headline ? RES.headline : "Results on held-out test jobs");
  const names = ["M1 TF-IDF", "M2 MiniLM (pretrained)", "M3 MiniLM (fine-tuned)"];
  const mc = ["nDCG@10", "P@5", "MRR", "macro-F1", "ROC-AUC"];
  const fmt = v => (v === undefined || v === null ? "—" : Number(v).toFixed(3));
  const hdr = ["Model", ...mc].map(t => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.dk2 }, align: t === "Model" ? "left" : "center" } }));
  const rows = names.map((nm, i) => [{ text: nm, options: { bold: i === 2, color: i === 2 ? H.accent1 : H.lt1 } },
    ...mc.map(c => ({ text: fmt(RES && RES.table && RES.table[nm] ? RES.table[nm][c] : null), options: { align: "center", bold: i === 2, color: i === 2 ? H.accent1 : H.lt2 } }))]);
  s.addTable([hdr, ...rows], { x: 0.5, y: 1.45, w: 9.0, colW: [2.75, 1.25, 1.25, 1.25, 1.25, 1.25], fontSize: 13,
    border: { type: "solid", pt: 0.5, color: H.accent5 }, rowH: 0.45, fill: { color: H.dk1 } });
  if (RES) {
    s.addChart(pres.charts.BAR, [{ name: "nDCG@10", labels: ["M1 TF-IDF", "M2 pretrained", "M3 fine-tuned"], values: names.map(nm => RES.table[nm]["nDCG@10"]) }], {
      x: 0.5, y: 3.4, w: 5.0, h: 1.85, barDir: "bar", chartColors: [H.accent6, H.lt2, H.accent1], varyColors: true,
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", dataLabelFontSize: 11, dataLabelColor: H.lt1, dataLabelFontFace: "+mn-lt",
      catAxisLabelColor: H.lt2, catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 11, valAxisHidden: true, valAxisMinVal: 0,
      valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, catAxisLineShow: false });
    card(s, 5.8, 3.45, 3.7, 1.75, CARD, "takeaway", ORANGE);
    T(s, RES.takeaway || "", { x: 6.0, y: 3.6, w: 3.3, h: 1.5, fontSize: 12 });
  } else {
    card(s, 0.5, 3.5, 9.0, 1.45, CARD, "pending", ORANGE);
    T(s, [{ text: "Filled from the notebook run (sections 7, 8 and 11).", options: { bold: true, breakLine: true } },
          { text: "Read it as: M2 vs M1 = does meaning beat keywords? M3 vs M2 = did fine-tuning teach the model what “fit” means?", options: { color: MUTED, fontSize: 12 } }],
      { x: 0.75, y: 3.7, w: 8.5, h: 1.1, fontSize: 15 });
  }
  s.addNotes(RES && RES.notes ? RES.notes : "Read the main metric, nDCG@10, for the three models. First M2 against M1: does meaning beat keywords? Then M3 against M2: did fine-tuning on labelled pairs help, and on which metrics? If fine-tuning helps only a little, say why honestly: the pretrained model is already strong, the labels are partly subjective, and there are only about 5,000 training pairs.");

  // ================================================================ 12 robustness
  s = content("Results", "Analysis", "Beyond the scores");
  const an = [["FaClone", "Keyword stuffing", RES && RES.stuffing ? `Score moved toward Good Fit by ${RES.stuffing.tfidf} for TF-IDF vs ${RES.stuffing.ft} for the fine-tuned model.` : "Paste the job's skills into every No Fit CV: 0% = ignored, 100% = fully fooled. Keyword models move a lot; meaning-based models barely move."],
              ["FaRulerHorizontal", "Whole CV vs first 256 tokens", RES && RES.chunk ? RES.chunk : "Chunk + average compared with plain truncation: does reading the whole CV improve ranking?"],
              ["FaProjectDiagram", "Embedding map", RES && RES.tsne ? RES.tsne : "t-SNE of pool CVs coloured by category, with a silhouette score: do job families form clusters?"],
              ["FaBug", "Error analysis", "The most confident mistakes: career changers, vague job ads, very short CVs, borderline labels."]];
  for (let i = 0; i < 4; i++) {
    const col = i % 2, row = Math.floor(i / 2), x = 0.5 + col * 4.6, y = 1.45 + row * 1.8;
    card(s, x, y, 4.4, 1.62, CARD, "analysis-" + i);
    await badge(s, an[i][0], x + 0.22, y + 0.22, 0.48);
    T(s, an[i][1], { x: x + 0.85, y: y + 0.25, w: 3.4, h: 0.35, fontSize: 15, bold: true });
    T(s, an[i][2], { x: x + 0.85, y: y + 0.65, w: 3.4, h: 0.9, fontSize: 11, color: MUTED });
  }
  s.addNotes("Four extra analyses. The keyword stuffing test shows a keyword model is easily fooled by pasted buzzwords while the semantic model barely moves. I compare reading the whole CV in chunks with reading only its first 256 tokens. The embedding map shows whether CVs of the same job family cluster together. And I look at the model's most confident mistakes to understand where it fails.");

  // ================================================================ 13 architecture
  pres.addSection({ title: "Product" });
  s = content("Product", "System architecture", "From notebook to a working Django platform");
  const box = (x, y, w, h, t, sub, hl) => { card(s, x, y, w, h, hl ? CARD : BG, "arch-" + t, hl ? ORANGE : LINE);
    T(s, t, { x: x + 0.12, y: y + 0.1, w: w - 0.24, h: 0.3, fontSize: 13, bold: true, color: hl ? ORANGE : CREAM });
    T(s, sub, { x: x + 0.12, y: y + 0.42, w: w - 0.24, h: h - 0.5, fontSize: 10, color: MUTED }); };
  box(0.5, 1.45, 2.1, 1.0, "Browser", "Django templates, HTMX, Tailwind, small JS (score rings, map)");
  box(2.95, 1.45, 2.4, 1.0, "Django 5 views", "portal: recruiter · candidate · admin, role-based access");
  box(5.7, 1.45, 3.8, 1.0, "services.py", "clean + embed + save; rank CVs for a job; rank jobs for a CV; quick match");
  box(0.5, 3.0, 2.95, 1.25, "engine.py", "model singleton: fine-tuned M3 if present, else pretrained M2; auto device CUDA / MPS / CPU", true);
  box(3.75, 3.0, 2.85, 1.25, "index.py", "in-memory NumPy matrix (N × 384); search = one matrix product + argsort", true);
  box(6.9, 3.0, 2.6, 1.25, "SQLite", "Candidate, Job, Application; vectors as float32 bytes; skills as JSON");
  arrow(s, 2.6, 1.95, 2.95, 1.95); arrow(s, 5.35, 1.95, 5.7, 1.95);
  arrow(s, 6.6, 2.45, 2.0, 3.0); arrow(s, 7.6, 2.45, 5.2, 3.0); arrow(s, 8.6, 2.45, 8.2, 3.0);
  T(s, [{ text: "Commands: ", options: { bold: true, color: CREAM } }, { text: "import_pool · import_jobs · rebuild_embeddings · seed_demo     ", options: { color: MUTED } },
        { text: "Signals: ", options: { bold: true, color: CREAM } }, { text: "index refreshes when a CV or job is saved     ", options: { color: MUTED } },
        { text: "Tests: ", options: { bold: true, color: CREAM } }, { text: "unit tests with a fake model + Playwright end-to-end", options: { color: MUTED } }],
    { x: 0.5, y: 4.5, w: 9.0, h: 0.6, fontSize: 11 });
  s.addNotes("I turned the model into a working platform with Django 5. The browser talks to Django views for three roles: recruiter, candidate and admin. The services layer cleans text, embeds it and ranks. The engine loads the model once, uses my fine-tuned model if it's there, and picks the GPU, Apple's MPS or the CPU automatically. All vectors live in one NumPy matrix in memory, so a search is one matrix multiplication. SQLite stores the CVs, jobs and applications, with each vector saved as bytes. There are management commands to import the data, signals that refresh the index when something changes, unit tests and a full browser test.");

  // ================================================================ 14 tech stack
  s = content("Product", "Tech stack", "Tools used, and why");
  const stack = [["FaFire", "PyTorch", "tensors, autograd, GPU / MPS"], ["FaBrain", "sentence-transformers", "MiniLM, trainer, CosineSimilarityLoss"],
                 ["FaDatabase", "Hugging Face datasets", "fit pairs + CV pool download"], ["FaChartBar", "scikit-learn · SciPy", "TF-IDF, metrics, t-SNE, splits"],
                 ["FaPython", "Django 5", "web app, auth, admin, ORM"], ["FaTable", "SQLite · NumPy", "storage + in-memory vector index"],
                 ["FaBolt", "HTMX · Tailwind", "live updates without a JS framework"], ["FaFilePdf", "pypdf", "read uploaded PDF CVs"],
                 ["FaCloud", "Google Colab T4", "notebook training on a free GPU"], ["FaVial", "Django tests · Playwright", "unit + end-to-end tests"]];
  for (let i = 0; i < 10; i++) {
    const col = i % 2, row = Math.floor(i / 2), x = 0.5 + col * 4.6, y = 1.4 + row * 0.74;
    card(s, x, y, 4.4, 0.62, CARD, "stack-" + i);
    await badge(s, stack[i][0], x + 0.12, y + 0.09, 0.44);
    T(s, [{ text: stack[i][1], options: { bold: true } }, { text: "   " + stack[i][2], options: { color: MUTED, fontSize: 11 } }],
      { x: x + 0.7, y: y + 0.17, w: 3.6, h: 0.3, fontSize: 13 });
  }
  s.addNotes("This is the full stack. PyTorch and sentence-transformers for the model and training, Hugging Face datasets for the data, scikit-learn and SciPy for the baseline, metrics and plots. The product is Django 5 with SQLite and an in-memory NumPy index, HTMX and Tailwind for the interface, and pypdf to read uploaded CVs. Training runs on a free Colab T4 GPU, and the code is covered by Django unit tests and a Playwright browser test.");

  // ================================================================ 15 two sides
  s = content("Product", "Two sides, one model", "The same vectors answer two questions");
  shot(s, "pipeline.jpg", 0.5, 1.45, 4.3, "Recruiter pipeline board");
  shot(s, "candidate.jpg", 5.2, 1.45, 4.3, "Candidate best-fit jobs");
  T(s, [{ text: "Recruiter: job → CVs. ", options: { bold: true, color: ORANGE } }, { text: "Pipeline by status, sorted by fit inside each column.", options: { color: MUTED } }],
    { x: 0.5, y: 4.4, w: 4.3, h: 0.6, fontSize: 12 });
  T(s, [{ text: "Candidate: CV → jobs. ", options: { bold: true, color: ORANGE } }, { text: "Best-fit jobs with their cosine score, invites, applications.", options: { color: MUTED } }],
    { x: 5.2, y: 4.4, w: 4.3, h: 0.6, fontSize: 12 });
  s.addNotes("Because CVs and jobs live in the same vector space, one model serves both sides. On the left, the recruiter's pipeline: everyone who applied or was invited, sorted by fit within each status. On the right, the candidate sees their best-fit jobs; this backend Python developer's top matches are full-stack and Django roles at around 0.76.");

  // ================================================================ 16 explainable
  s = content("Product", "Responsible AI", "Explained scores, human decisions");
  shot(s, "why_match.jpg", 0.5, 1.45, 5.0, "Why this match panel");
  const pr = [["Honest score", "the raw cosine similarity, 3 decimals; no “95% match” labels"],
              ["Why this match?", "matched vs missing skills; skills explain the score, never change it"],
              ["Private by default", "e-mails, phones, links removed before storing; the model runs locally"],
              ["A person decides", "FitFinder orders and explains, never rejects anyone on its own"]];
  for (let i = 0; i < 4; i++) {
    const y = 1.45 + i * 0.8;
    T(s, [{ text: pr[i][0], options: { bold: true, breakLine: true } }, { text: pr[i][1], options: { color: MUTED, fontSize: 11 } }],
      { x: 5.85, y, w: 3.65, h: 0.72, fontSize: 13 });
  }
  s.addNotes("I designed the product to be explainable and responsible. The score shown is the raw cosine similarity, never an inflated percentage. Every match has a Why this match panel with the matched and missing skills. Personal contact details are removed before anything is stored, and the model runs locally. And the system never rejects anyone: it orders and explains, a person decides.");

  // ================================================================ 17 platform
  s = content("Product", "Platform", "Running locally today");
  shot(s, "admin.jpg", 0.5, 1.45, 5.0, "Admin platform overview");
  const kp = [["2,483", "CVs indexed"], ["483", "open jobs"], ["211", "applications"], ["384", "numbers per text"]];
  for (let i = 0; i < 4; i++) {
    const col = i % 2, row = Math.floor(i / 2), x = 5.85 + col * 1.85, y = 1.45 + row * 1.2;
    card(s, x, y, 1.7, 1.05, CARD, "kpi-" + i);
    T(s, kp[i][0], { x: x + 0.15, y: y + 0.1, w: 1.45, h: 0.55, fontSize: 24, bold: true, color: ORANGE });
    T(s, kp[i][1], { x: x + 0.15, y: y + 0.65, w: 1.45, h: 0.3, fontSize: 10, color: MUTED });
  }
  T(s, "The admin page shows which model is loaded (pretrained M2 or fine-tuned M3), the device, and warns if stored vectors come from a different model.",
    { x: 5.85, y: 3.95, w: 3.65, h: 0.9, fontSize: 11, color: MUTED });
  s.addNotes("This is the admin overview of the running platform: 2,483 CVs indexed, 483 open jobs and 211 applications in the demo data. It shows exactly which model is loaded and on which device, and it warns if some stored vectors were made by a different model, because scores from two models aren't comparable.");

  // ================================================================ 18 limitations
  pres.addSection({ title: "Close" });
  s = content("Close", "Limitations & next steps", "What I'd do next");
  const lim = [["English, US data", "results may not transfer to Egyptian or Arabic CVs"],
               ["Noisy labels", "“fit” is partly subjective"],
               ["Seen CVs", "476 of 477 test CVs appear in training with other jobs"],
               ["Bias risk", "past labels can carry bias; a person always decides"]];
  const nxt = [["Arabic & Egyptian CVs", "multilingual MiniLM"], ["Cross-encoder re-ranking", "re-score the top 20 precisely"],
               ["Recruiter feedback", "learn from real shortlists"], ["Deploy", "PostgreSQL + pgvector, Docker"]];
  T(s, "LIMITATIONS", { x: 0.5, y: 1.4, w: 4.4, h: 0.3, fontSize: 10, bold: true, color: MUTED, charSpacing: 2 });
  T(s, "NEXT STEPS", { x: 5.1, y: 1.4, w: 4.4, h: 0.3, fontSize: 10, bold: true, color: ORANGE, charSpacing: 2 });
  for (let i = 0; i < 4; i++) {
    const y = 1.8 + i * 0.8;
    card(s, 0.5, y, 4.4, 0.68, CARD, "lim-" + i);
    T(s, [{ text: lim[i][0] + ": ", options: { bold: true } }, { text: lim[i][1], options: { color: MUTED } }], { x: 0.7, y: y + 0.17, w: 4.0, h: 0.4, fontSize: 12 });
    card(s, 5.1, y, 4.4, 0.68, CARD, "next-" + i, ORANGE);
    T(s, [{ text: nxt[i][0] + ": ", options: { bold: true, color: ORANGE } }, { text: nxt[i][1], options: { color: MUTED } }], { x: 5.3, y: y + 0.17, w: 4.0, h: 0.4, fontSize: 12 });
  }
  s.addNotes("Limitations: the data is English and mostly American, the fit labels are partly subjective, almost all test CVs also appear in training with other jobs, and a model trained on past decisions can carry bias, which is why a person always decides. Next: Arabic and Egyptian CVs with a multilingual model, a cross-encoder to re-rank the top results, learning from recruiters' real shortlists, and deployment with PostgreSQL and pgvector in Docker.");

  // ================================================================ 19 close
  s = pres.addSlide({ masterName: "COVER", sectionTitle: "Close" });
  s.addText([{ text: "Meaning beats", options: { breakLine: true } }, { text: "keywords.", options: { color: C.accent1 } }], { placeholder: "title" });
  T(s, "A fine-tuned sentence transformer turns CV screening into a fast, explainable ranking, running in a real product.",
    { x: 0.6, y: 3.8, w: 6.4, h: 0.6, fontSize: 15, color: MUTED });
  T(s, "Live demo  ·  Questions", { x: 0.6, y: 4.75, w: 6, h: 0.4, fontSize: 18, bold: true, color: ORANGE });
  ring(s, 7.55, 1.45, 1.75, "384", "NUMBERS");
  T(s, "per CV, per job,\none matrix product", { x: 7.25, y: 3.35, w: 2.35, h: 0.6, fontSize: 11, color: MUTED, align: "center" });
  s.addNotes(RES && RES.closing ? RES.closing : "To sum up: keyword screening misses good candidates and is easy to fool. A transformer that understands meaning, fine-tuned on labelled pairs, ranks CVs by real fit, and it's fast and explainable enough to run as a real product. Now let me show it live.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT, RES ? "(with results)" : "(results pending)");
})();
