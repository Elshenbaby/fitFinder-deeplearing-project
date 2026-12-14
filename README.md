# FitFinder: Semantic CV-to-Job Matching

**Deep learning course project** · Mohamed Ayman Amin El-Shenbaby · AI Engineering, Faculty of Engineering, Tanta University

FitFinder ranks CVs for a job description (and jobs for a CV) by **meaning instead of keywords**. A transformer turns every CV and job into a vector, and a version of the model **fine-tuned on labelled CV-job pairs** learns what a good fit means in recruitment. The best model runs in a live web demo that shows a fit score plus the matched and missing skills for every candidate.

> **Value proposition:** a ranked shortlist for any job in seconds, ordered by real fit rather than by who copied the right keywords.

## Folder contents

| File | What it is |
|---|---|
| `FitFinder - CV to Job Matching.ipynb` | **The whole project**: data, cleaning, analysis, 3 models, evaluation, tests, demo, conclusion |
| `app.py` | The same demo as a standalone app (uses the model the notebook saves) |
| `requirements.txt` | Python packages |
| `FitFinder - Presentation.pptx` | 14-slide deck with speaker notes on every slide |
| `FitFinder - Project Notes.docx` / `.pdf` | Full notes: walkthrough of every notebook section, concepts, metrics, Q&A |
| `Project proposal.pdf` | Problem, value proposition, data, architecture, methods, evaluation plan |
| `PRESENTATION_NOTES.md` | Slide outline, demo script and answers to likely questions |

## How to run

### Option A: Google Colab (recommended)
1. Upload the notebook to [colab.research.google.com](https://colab.research.google.com).
2. *Runtime → Change runtime type → **T4 GPU***.
3. *Runtime → **Run all***. It takes about 30–40 minutes. The datasets download automatically, so no Kaggle account is needed.
4. The last section prints a public `gradio.live` link to the demo.
5. *File → Download → .ipynb* to keep the notebook **with all its outputs** for submission.

### Option B: Cursor / VS Code with the Colab extension
Install the **Colab** extension (by Google), open the notebook, then *Select Kernel → Colab → New Colab Server → GPU (T4)* and *Run All*. The cells run on Colab's GPU and the outputs are saved in the local file.

### Running the demo app on its own
After the notebook finishes, download the `fitfinder-minilm` folder it creates (Colab file browser → right-click → Download) and put it next to `app.py`:
```bash
pip install -r requirements.txt
python app.py
```

## Method in brief

| Model | Idea |
|---|---|
| **M1: TF-IDF** | Keyword baseline: only shared words count (how classic ATS filters work) |
| **M2: MiniLM, pretrained** | `all-MiniLM-L6-v2` sentence embeddings (384-d vectors) + cosine similarity, no training |
| **M3: MiniLM, fine-tuned** | Same bi-encoder trained on ~5k labelled pairs with `CosineSimilarityLoss` (Good Fit = 1, Potential = 0.5, No Fit = 0) |

* **Data:** [resume-job-description-fit](https://huggingface.co/datasets/cnamuangtoun/resume-job-description-fit) (~8k labelled pairs) and the [Kaggle Resume Dataset](https://www.kaggle.com/datasets/snehaanbhawal/resume-dataset) (~2.4k CVs, 24 categories) as the search pool.
* **Cleaning:** personal data removed (e-mails, phones, URLs); glued scraped words split (`ReconciliationsFinancial` → `Reconciliations Financial`).
* **Split by job:** test and validation jobs are never seen in training.
* **Long CVs:** split into ~180-word chunks whose embeddings are averaged (compared with plain truncation).
* **Evaluation:** ranking (nDCG@10, Precision@5, MRR per test job) and classification (macro-F1 with thresholds tuned on validation, ROC-AUC, Spearman ρ).
* **Extra analysis:** keyword-stuffing robustness test, error analysis, t-SNE embedding map with silhouette score.

## Results
After running the notebook, copy the results table from Section 7 here.

| Model | nDCG@10 | P@5 | MRR | macro-F1 | ROC-AUC |
|---|---|---|---|---|---|
| M1 TF-IDF | | | | | |
| M2 MiniLM (pretrained) | | | | | |
| M3 MiniLM (fine-tuned) | | | | | |

## Limitations
* English, mostly US data; fit labels are partly subjective.
* Almost all test CVs also appear in training paired with other jobs, so results on completely new CVs may be lower.
* The model can inherit bias from past fit labels. FitFinder is decision support, and a person makes the final decision.

## References
1. Reimers & Gurevych, *Sentence-BERT*, EMNLP 2019.
2. Wang et al., *MiniLM*, NeurIPS 2020.
3. Vaswani et al., *Attention Is All You Need*, NeurIPS 2017.
4. Järvelin & Kekäläinen, *Cumulated gain-based evaluation of IR techniques* (nDCG), ACM TOIS 2002.

## Created by

[Mohamed Elshenbaby](https://www.linkedin.com/in/mohamed-el-shenbaby-433a06244/)
