# FitFinder: presentation notes

About 10 minutes of talking plus a 2-minute live demo. Each slide lists what to show and what to say.

## Slide outline

**1. Title**
FitFinder: semantic CV-to-job matching with fine-tuned sentence transformers. Your name, course.

**2. The problem**
- One job opening gets hundreds of CVs; screening is slow.
- Companies filter with keyword search (ATS). It misses good candidates who use different words, and it rewards keyword stuffing.
- *Say:* "Matching a CV to a job is a meaning problem, not a word-counting problem."

**3. The idea and value proposition**
- Turn each CV and job into a vector that captures meaning; close vectors = good fit.
- Fine-tune the model on labelled pairs so it learns what fit means.
- *Value:* a ranked shortlist in seconds, with matched and missing skills that explain every score.

**4. Data**
- ~8,000 CV-job pairs labelled No / Potential / Good Fit, plus 2,400 CVs in 24 categories for the demo.
- Show the label chart and the text-length chart.
- *Say:* "Half the pairs are No Fit, so I use macro-F1, not accuracy. Most CVs are longer than the 256 tokens the model can read, so I split them into chunks."
- *Say:* "I split by job, so test jobs are never seen in training. That's the real use case: a recruiter pastes a new job."

**5. Architecture**
- Show the diagram from the proposal: CVs embedded once offline; a new job is embedded and compared with every CV by cosine similarity.

**6. Three models**
- M1 TF-IDF (keywords), M2 pretrained MiniLM (meaning, no training), M3 fine-tuned MiniLM (meaning + what "fit" means).
- Show the loss formula: the cosine score is trained to match the label (1 / 0.5 / 0).

**7. Results**
- Show the results table and the bar chart. Read out the main metric, nDCG@10, for the three models.
- Show the score-distribution plots: less overlap between colours = a better model.

**8. Robustness and analysis**
- Keyword stuffing test: how far a bad CV's score moves when the job's skills are pasted in, for TF-IDF vs the fine-tuned model.
- t-SNE map: CVs of the same category cluster together.
- One or two of the biggest mistakes and why they happen (career changers, borderline labels).

**9. Live demo** (see the script below)

**10. Limitations and future work**
- English/US data, subjective labels, test CVs also seen in training with other jobs, bias risk → decision support only.
- Future: Arabic/Egyptian CVs with a multilingual model, a cross-encoder re-ranker, learning from recruiter feedback.

## Demo script (2 minutes)
1. Open the `gradio.live` link from the last notebook cell **before** the presentation starts.
2. **Find candidates:** paste a short job you prepared (e.g. an accountant role: "Accountant with GAAP, reconciliations, month-end close, SAP"). Click *Rank CVs*. Point at the category column (mostly Accountant/Finance) and the matched/missing skills.
3. **Find jobs:** paste a short CV paragraph (e.g. "Python developer, Django REST APIs, PostgreSQL, Docker"). Show the top jobs and the "skills to add" column.
4. *Say:* "Every CV was embedded once in advance, so each search is one matrix multiplication. That's why it's instant."

## Six concepts to be able to explain
1. **Embedding:** a vector of 384 numbers that represents a text's meaning.
2. **Cosine similarity:** how closely two vectors point the same way. It's the match score.
3. **Transformer / self-attention:** each word looks at every other word, so the model understands phrases in context.
4. **Fine-tuning with CosineSimilarityLoss:** training adjusts the weights so the cosine score of each pair matches its label: good pairs pulled together, bad pairs pushed apart.
5. **Bi-encoder:** job and CV go through the same network separately, so CVs can be embedded once and searched fast.
6. **nDCG@10:** measures whether the best candidates are at the top of the list, giving more credit for Good Fit than Potential Fit.

## Likely questions
- **Why not keyword search?** It only counts shared words; it misses synonyms and is fooled by stuffing (show the robustness test).
- **Why not ChatGPT?** It's slow and costly for thousands of CVs, not consistent between runs, and sending CVs to an external API is a privacy issue. A 22M-parameter model runs locally and gives the same score every time.
- **Why split by job?** So the test measures new jobs. A random split would put the same job in train and test (leakage).
- **Why chunk the CVs?** The model reads 256 tokens; most CVs are longer. Averaging chunk vectors uses the whole CV (compare the truncate vs chunk table).
- **Is it biased?** Names and contact details are removed, and a person always makes the decision. A full fairness audit is future work.
- **What if fine-tuning didn't help much?** Report it honestly: the pretrained model is already strong, the labels are noisy, and the training set is small (~5k pairs). The results table shows where it helps (e.g. classification) and where it doesn't.
