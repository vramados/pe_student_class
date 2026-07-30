# Prompt Engineering Student Lab

Categorize a manager's email inbox (BrightPath / Yesterbox) to learn why **prompt engineering** matters.

Focus on **prompt text**, not Python. Prompt workfiles are already set up for you.

---

## 1) Get the code (git clone)

You need Git installed ([git-scm.com](https://git-scm.com/)).

Open a terminal (PowerShell on Windows, Terminal on macOS/Linux) and run:

```powershell
git clone https://github.com/vramados/pe_student_class.git
cd pe_student_class
```

If your instructor gave you a zip instead of GitHub access:

1. Unzip the project.
2. Change into the unzipped folder (it should contain `run.py` and `requirements.txt`).

Confirm you are in the right folder. You should see `run.py`, `requirements.txt`, `.env.example`, and folders `prompts/`, `lib/`, `sample_data/`.

```powershell
dir          # Windows
# ls         # macOS / Linux
```

---

## 2) Create a Python virtual environment

Use **Python 3.10+**. Check your version:

```powershell
python --version
```

If `python` is not found, try `py --version` on Windows, or install Python from [python.org](https://www.python.org/downloads/) (enable **Add Python to PATH**).

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If activation is blocked by policy, run this once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1
```

When the environment is active, your prompt usually starts with `(.venv)`.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## 3) Install dependencies (pip)

With `.venv` activated, from the project root:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

This installs packages listed in `requirements.txt` (OpenAI/Anthropic clients, pandas, rich, etc.).

If install fails, make sure:

- your virtual environment is activated (`(.venv)` is visible)
- you are in the project folder that contains `requirements.txt`
- you have network access

---

## 4) Configure your LLM credentials (`.env` file)

The lab calls an LLM. Credentials are **not** stored in the repo. You create a local `.env` file.

### What you need to bring

Ask your instructor which option you are using, then collect:

| Item | What it is | Example |
|---|---|---|
| Provider | Which API style to use | `openai`, `ollama`, `gateway`, `anthropic` |
| API base URL | Endpoint for chat completions | `https://api.openai.com/v1` |
| API key | Secret token (or empty if no auth) | `sk-...` or blank |
| Model name | Exact model id to call | `gpt-4o-mini`, `llama3.2`, etc. |

**Do not paste your real key into chat, email, Slack, or GitHub.**

### Create the `.env` file

The repo includes a template named `.env.example`.

**Windows**

```powershell
copy .env.example .env
notepad .env
```

**macOS / Linux**

```bash
cp .env.example .env
nano .env
```

You can also open `.env` in VS Code or Cursor.

### Fill in the values

Minimum fields:

```env
LLM_PROVIDER=openai
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=sk-your-key-here
LLM_MODEL=gpt-4o-mini
TEMPERATURE=0
```

#### OpenAI

```env
LLM_PROVIDER=openai
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

#### School / enterprise OpenAI-compatible gateway

```env
LLM_PROVIDER=gateway
LLM_API_BASE=https://YOUR-GATEWAY-URL/v1
LLM_API_KEY=your-gateway-key
LLM_MODEL=your-model-name
```

If your gateway needs **no key**, leave it empty:

```env
LLM_API_KEY=
```

#### Local Ollama

```env
LLM_PROVIDER=ollama
LLM_API_BASE=http://localhost:11434/v1
LLM_API_KEY=
LLM_MODEL=llama3.2
```

Start Ollama and pull the model first (example: `ollama pull llama3.2`).

#### Anthropic

```env
LLM_PROVIDER=anthropic
LLM_API_BASE=
LLM_API_KEY=sk-ant-...
LLM_MODEL=claude-sonnet-4-5
```

### Important rules about `.env`

- `.env` stays on **your machine only**.
- Never commit `.env` to git (it is gitignored).
- Never share screenshots that show a full API key.
- If the app says `LLM is not configured`, your `.env` is missing, in the wrong folder, or missing `LLM_API_BASE` / `LLM_MODEL`.

### Quick check after configuring

```powershell
python run.py --limit 1
```

Success looks like:

- a line starting with `LLM ready | provider=... | model=...`
- categorization starts (may take a few seconds)

Failure usually means:

- `.env` not created, or not in the same folder as `run.py`
- wrong or missing API key
- wrong base URL
- virtual environment not activated / packages not installed

---

## 5) Part 1 — Categorization prompts (main lab)

```powershell
python run.py                         # uses prompts/weak.py (baseline)
python run.py --prompts promptv1
python run.py --prompts promptv2
python run.py --prompts promptv2 --structured
```

1. Run with `weak` first — expect many `NO_VALID_CATEGORY` results.
2. Improve prompts in `prompts/promptv1.py` (edit **only** the prompt strings).
3. Strengthen further in `prompts/promptv2.py`.
4. Leave `weak.py` unchanged so you can compare before vs after.
5. Compare prefixed CSV files under `output/`.

You only need to edit text inside the triple-quoted prompt strings.
Keep `{sender}`, `{subject}`, and `{body}` in the user prompt.

---

## 6) Part 2 — LLM-as-a-judge (stretch)

Framework is provided; you still write the judge prompts and finish one small function.

1. Write prompts in `judge/prompts.py` (replace placeholders).
2. Implement `score_one_email()` in `judge/evaluate.py`.
3. Target JSON shape: `lib/schemas.py` -> `JUDGE_OUTPUT_SCHEMA`.
4. Run:

```powershell
python run.py --prompts promptv2 --structured --judge --limit 5
```

If judge work is incomplete, you will see a clear **Judge not ready** message.

---

## Project layout

```
pe_student_class/
├── run.py
├── requirements.txt
├── .env.example          <- copy to .env (do not commit .env)
├── prompts/
│   ├── weak.py           <- baseline (leave as-is)
│   ├── promptv1.py       <- your improved prompts
│   └── promptv2.py       <- your strongest prompts
├── judge/                <- Part 2 skeleton
├── lib/
├── sample_data/
└── output/               <- created when you run
```

---

## Troubleshooting

| Problem | What to try |
|---|---|
| `python` not found | Install Python 3.10+, or use `py -3` on Windows |
| Cannot activate `.venv` | Run the ExecutionPolicy command above, then activate again |
| `No module named ...` | Activate `.venv`, then `pip install -r requirements.txt` |
| `LLM is not configured` | Create `.env` from `.env.example` next to `run.py` and fill values |
| Auth / 401 errors | Check `LLM_API_KEY` and `LLM_API_BASE` with your instructor |
| `ModuleNotFoundError` for prompts/lib | Run commands from the project root (folder that contains `run.py`) |
