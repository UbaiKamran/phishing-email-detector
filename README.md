# Phishing Email Security System (Group # 11)

**Live demo: https://mailphish.vercel.app**

A machine learning web app that reads an email's subject and body and tells you whether it
looks like **phishing** or **legitimate**. It shows the words that led to that answer and how
strongly the wording leans that way. It also checks the links, sender and attachments with
simple rules.

Built with scikit-learn (TF-IDF + Linear SVM) and FastAPI, with a plain HTML, CSS and JavaScript page.

> This is a study aid, not a safety guarantee. New kinds of phishing can get through, and genuine
> security notices can be flagged. Email text is never stored or logged.

## How to run

You need **Python 3.12 or 3.13**. Python 3.14 does not work, because the scikit-learn version
used here is not available for it. The trained model is included, so there is nothing to train.

Open a terminal **in this folder** and use one of these options.

### Option 1: uv (one command)

If you have [uv](https://docs.astral.sh/uv/), this gets the right Python, installs everything and starts the app:

    uv run --no-project --python 3.12 --with-requirements requirements.txt uvicorn main:app

### Option 2: Python and pip

**Windows** (if you have 3.12, write `-3.12` instead of `-3.13`):

    py -3.13 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m uvicorn main:app

**macOS or Linux:**

    python3.12 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m uvicorn main:app

The first two lines are needed only once. After that, the last line starts the app.

### Open the app

Go to **http://127.0.0.1:8000** in your browser. Press `Ctrl+C` in the terminal to stop.

### If something goes wrong

| Problem | Fix |
|---|---|
| `No matching distribution found for scikit-learn==1.6.1` | You are using Python 3.14. Use 3.12 or 3.13. |
| `Could not import module "main"` | The terminal is in the wrong folder. Open it in the folder that contains `main.py`. |
| The port is already in use | Add `--port 8001` to the end of the command and open http://127.0.0.1:8001. |

## What you can do

- **Check an email:** paste it, open a saved `.eml` file, or click one of the ready-made examples.
  You get a verdict, the words that moved the model each way, and separate checks on links, sender
  and attachments. No link is ever opened.
- **Spot the phish:** judge eight example emails and compare your score with the model's.
- **Inside the model:** the four-model comparison, how it works and what it can't do.

If the wording looks fine but a rule finds a problem, the page says "Check before you trust it".
The rules never change the model's own answer.

## How it works

1. **Clean the text.** Capitals, HTML and numbers are standardised. Website and email domains are kept as evidence.
2. **Turn words into numbers.** TF-IDF weighs words and word pairs by how telling they are.
3. **Decide.** A Linear SVM adds up the weights and picks a side. If the email is too close to
   the decision boundary, the page says "Hard to tell" instead of picking one.

## Results

The final dataset has 10,679 emails from six public collections: 5,903 legitimate and 4,776 phishing.
80% were used for training and 20% for testing.

| Model | Test F1 | Unseen legitimate accepted | Unseen phishing caught |
|---|---|---|---|
| **Linear SVM (used here)** | **99.3%** | 96.1% | **17.9%** |
| Logistic Regression | 99.2% | 96.8% | 15.6% |
| Naive Bayes | 98.6% | 97.8% | 4.6% |
| Random Forest | 98.7% | 95.0% | 2.9% |

"Unseen" means a whole email collection was hidden during training. The model does very well on
email like its training data, but misses most phishing of a kind it has never met.

**Other limits:** the training emails are old and in English, so modern scams, Urdu and Roman Urdu
are not handled reliably. The contents of attachments are not scanned.

Dataset: [Phishing Email Curated Datasets](https://zenodo.org/records/8339691) by Champa, Rabbi and Zibran (2023), CC BY 4.0.

## What's in this folder

| File | What it is |
|---|---|
| `Phishing_Email_Security_System_ML_Project.ipynb` | The full ML project: data, cleaning, four models compared, selection, evaluation. |
| `phishing_model.joblib` | The trained model (TF-IDF + Linear SVM). |
| `main.py` | FastAPI backend: serves the page and the endpoints below. |
| `email_preprocessing.py` | Text cleaning, identical in training and prediction. |
| `email_checks.py` | Rules for links, sender and attachments, and reading `.eml` files. Separate from the model. |
| `static/` | The web page: `index.html`, `style.css`, `app.js`, and the example emails in `emails.js`. |
| `test_app.py`, `test_checks.py` | Automated tests for the backend and the rules. |
| `requirements.txt` | The Python packages the app needs. |

## Endpoints

| Address | What it does |
|---|---|
| `GET /` | The web page |
| `POST /predict` | Checks an email sent as JSON: `subject`, `body`, and optionally `sender`, `reply_to`, `attachments` |
| `POST /read-eml` | Reads a saved `.eml` file (up to 10 MB) and returns its parts |
| `GET /health` | Shows that the server is running |

While the app is running, you can try them at http://127.0.0.1:8000/docs.

## Run the tests

With uv:

    uv run --no-project --python 3.12 --with-requirements requirements.txt --with pytest --with httpx python -m pytest

Or on Windows, after Option 2 (on macOS or Linux, use `.venv/bin/python`):

    .venv\Scripts\python -m pip install pytest httpx
    .venv\Scripts\python -m pytest

## Train the model again (optional)

Open the notebook in Google Colab and choose **Runtime > Run all**. The data downloads automatically.
At the end you get `phishing_model_package.zip`. Copy its `phishing_model.joblib` and
`email_preprocessing.py` into this folder, and change the `scikit-learn` and `joblib` versions in
`requirements.txt` to the ones listed in the zip. The model must be loaded with the same versions
that saved it. Keep `fastapi` and `uvicorn` in the file.

## Deploy free on Render

1. Upload everything in this folder (keep the `static` folder) to a GitHub repository.
2. On render.com choose **New > Web Service** and select the repository.
3. Language: Python 3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add environment variable `PYTHON_VERSION = 3.12.8`, choose the Free instance, and deploy.

A free service sleeps after 15 minutes without visitors, so open it a minute before your demo.
