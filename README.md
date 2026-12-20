# SourceCheck

A complete local website that checks an answer against a reference document. React provides the interface; a Python FastAPI backend checks claims and saves results in SQLite. No paid AI API, model download, or API key is required.

**Source support is not the same as real-world truth.** This is a transparent, deterministic demonstration, not a general fact-checking model.

## Run the website

Install Python 3.12+ and Node.js 22.12+ (or Node.js 24+). Tested here with Python 3.14 and Node.js 24. Open a terminal in this project folder and run:

```bash
python run.py
```

Open **http://127.0.0.1:8000**. Keep the terminal running. Press Ctrl+C to stop it.

The first run creates `.venv`, installs the pinned Python packages, installs the locked frontend packages, and builds React. It needs internet for these downloads. Later runs reuse the setup and built assets. The checker itself makes no external network calls. The browser UI, icons, and fonts are served locally. FastAPI's optional interactive `/docs` page uses its standard CDN-hosted documentation assets.

If port 8000 is busy:

```bash
python run.py --port 8001
```

For setup without starting a server, use `python run.py --setup-only`. Use `--rebuild` to force a frontend rebuild. On Windows, no environment activation or PowerShell policy change is needed.

## What is implemented

| Feature | Where to find it |
| --- | --- |
| Paste a reference and an answer | Answer checker screen |
| Upload a plain-text reference | Upload icon in the reference card |
| Claim-by-claim verdicts | Results cards |
| Supported, partial, unsupported, apparent contradictions | Four verdict categories and filters |
| Exact source passages and explanations | Each claim result |
| Possible off-topic statements | Off-topic filter and claim label |
| Required-fact coverage | Expand Required facts; one sentence per line |
| Covered, missing, and uncertain facts | Coverage section below results |
| Six original examples | Try an example menu |
| Complete four-verdict walkthrough | Default sample and example menu |
| Summary counts | Four result tiles |
| Saved checks, pagination, reopening | Check history screen |
| Delete a saved check | History trash button and confirmation dialog |
| JSON export | Results toolbar |
| Beginner-friendly in-app explanation | How it works screen |
| Mobile layout and labeled inputs | Responsive React interface |
| Input limits and readable errors | Browser and backend validation |
| Standalone CLI and reusable function | `cli.py`, `backend/checker.py` |
| Automated tests | `tests/` |

The scope is a local, single-user app. PDF/Word parsing, login, AI answer generation, multilingual understanding, and a shared public deployment were outside the guide's first version and are not included.

## A two-minute demonstration

1. Open the website. The museum example is already filled in.
2. Click **Check answer**.
3. Explain the four results:
   - Opening time directly matches: supported.
   - `$20` conflicts with the reference's `$10`: apparent contradiction.
   - Free entry for children matches, but the gift is unverified: partially supported.
   - Jupiter has no matching reference information: not supported and possibly off topic.
4. Explain the required-fact section: opening time is covered; the correct price is missing because the answer gives a conflicting price.
5. Open **Check history**, then reopen the saved result.
6. Show **How it works** and explain one limitation: paraphrases may not match.

For a longer presentation, read [the classroom walkthrough](docs/CLASSROOM_WALKTHROUGH.md).

## Run the CLI

The core CLI uses only Python's standard library:

```bash
python cli.py --reference examples/reference.txt --answer examples/answer.txt
```

With required facts and JSON:

```bash
python cli.py --reference examples/reference.txt --answer examples/answer.txt --required-facts examples/required-facts.txt --json
```

The CLI does not save history. Missing files, invalid text, or exceeded limits produce an error and exit code 2. Completed checks exit with 0 even when claims are unsupported: that is a valid result, not an execution error.

Reusable Python function:

```python
from backend.checker import check_answer

result = check_answer(
    "Entry costs $10.",
    "Entry costs $20.",
    required_facts=["Entry costs $10."],
)
print(result["claims"][0]["verdict"])  # contradicted
```

## How the rules work

The engine keeps sentences as claims. It normalizes capitalization, repeated whitespace, common negative contractions, and ending punctuation while retaining original text for evidence. Common abbreviations and decimal points are protected during sentence splitting.

1. A normalized sentence or conservatively extracted clause match is supported. Simple times (9:00 AM and 9 AM) and equivalent numeric formats are normalized.
2. Identical wording with an inserted `not` or different numeric values is flagged as an apparent contradiction. A few bound expressions such as “at least” are excluded from the number rule. Different formatting of equal numeric values is not treated as a conflict.
3. If the reference contains both a match and a conflict, return not_supported with both passages and a review explanation.
4. Simple affirmative compound statements may be split into clauses. If only some clauses match, the claim is partially supported. A complete reference sentence followed by an `and` addition can also be partially supported. These rules do not understand all conjunctions.
5. Otherwise, support is not established. Word overlap never produces a supported verdict.

The off-topic flag checks for zero content-word overlap after common words are removed. Required facts must themselves directly match the reference. A direct answer match is covered; an apparent conflict or no related vocabulary is missing; ambiguous wording is uncertain.

`ReferenceIndex` prepares lookup dictionaries and vocabulary once, avoiding repeated parsing of the whole source for every claim. The function performs no database operations and makes no network requests.

### Limits you should explain

- Paraphrases, pronouns, abbreviations outside the small built-in list, and evidence across sentences can be missed.
- Same-wording numeric differences do not always prove contradiction, especially lists, optional prices, or changing context.
- Partial support is a narrow prefix rule; it can leave additional supported details unverified.
- Coverage uses sentence matching. A fact embedded inside a longer sentence can be uncertain.
- Vocabulary overlap is a weak measure of topic. Synonyms can be wrongly flagged off topic.
- English number formatting is assumed for the numeric comparison rule.
- A source can itself be false. There is no confidence percentage or claim of universal accuracy.

**One change I would make next:** split sentences into independent factual claims, then evaluate that improvement on a larger set of paraphrases, negations, numbers, and mixed statements.

## Architecture and files

```text
React form → FastAPI routes → checking function → SQLite
     ↑            ↓
     └── JSON result, evidence, and saved history

CLI → the same checking function → terminal or JSON
```

| File | Responsibility |
| --- | --- |
| `run.py` | One-command setup and local server launch |
| `backend/checker.py` | Pure matching rules, sentence splitting, coverage |
| `backend/api.py` | HTTP validation, routes, static frontend serving |
| `backend/database.py` | Parameterized queries and atomic persistence |
| `backend/schema.sql` | Five related tables, constraints, indexes, triggers |
| `frontend/src/main.jsx` | React screens and UI interactions |
| `frontend/src/api.js` | Fetch requests and readable API errors |
| `frontend/src/styles.css` | Visual design and responsive breakpoints |
| `examples/` | Synthetic inputs and expected verdicts |
| `tests/` | Checker, CLI, API, and database tests |

### Database relationships

```mermaid
erDiagram
    documents ||--o{ checks : "reference for"
    checks ||--o{ claims : "has results"
    documents ||--o{ required_facts : "requires"
    checks ||--o{ fact_checks : "records coverage"
    required_facts ||--o{ fact_checks : "evaluated in"
```

`documents` stores immutable source snapshots. `checks` stores an answer, reference ID, rule version, and timestamp. `claims` stores each verdict, evidence, explanation, and topic flag. `required_facts` stores user-supplied facts for the document. `fact_checks` records their coverage for a particular check.

The SQLite file is `data/sourcecheck.db`, created automatically. Set `SOURCECHECK_DB` to use another path. For Supabase PostgreSQL setup, see [the Supabase guide](docs/SUPABASE_SETUP.md). Foreign keys are enabled per connection. A check and its results are written in one transaction. Deleting a check cascades to claims and fact checks; reference documents and required facts remain. Source and required-fact updates are blocked. Changing either in the interface creates a new source snapshot. Summary counts are derived rather than stored.

## HTTP API

Interactive reference: **http://127.0.0.1:8000/docs**. Machine-readable OpenAPI schema: `/openapi.json`.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Server status and checker version |
| GET | `/api/examples` | Six built-in cases |
| POST | `/api/documents` | Create reference snapshot with optional required facts |
| GET | `/api/documents/{id}` | Retrieve reference and required facts |
| POST | `/api/checks` | Evaluate and atomically save an answer |
| GET | `/api/checks/{id}` | Reopen results, coverage, and source |
| GET | `/api/checks?limit=20&offset=0&document_id=1` | Paginated history; document filter optional |
| DELETE | `/api/checks/{id}` | Delete the check and its result rows |

Create a document:

```json
{
  "title": "Museum information",
  "content": "Entry costs $10.",
  "required_facts": ["Entry costs $10."]
}
```

Use the returned document ID to create a check:

```json
{"document_id": 1, "answer_text": "Entry costs $20."}
```

Creation returns 201, retrieval returns 200, deletion returns 204 without a body. Unknown IDs return 404; invalid inputs return 422. API errors use `{"error":{"message":"..."}}` with field details for schema errors. Unexpected errors return a generic 500 response; details are logged on the backend.

Limits: title 200 characters; reference 50,000; answer 10,000; up to 20 required facts of 500 characters each. History pages default to 20 with a maximum of 100. Whitespace-only and punctuation-only source/answer text are rejected.

## Tests and verification

After the setup command, run on Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS/Linux:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

To test only the dependency-free engine and CLI:

```bash
python -m unittest discover -s tests -p test_checker.py -v
```

The tests use temporary databases, not your history. They cover the original examples, evidence retention, empty inputs, changed subjects, negation, numeric values, required facts, inconsistent references, sentence splitting, large repeated inputs, CLI output, API validation, history pagination, persistence across restarts, atomic rollback, foreign keys, and cascading deletion.

The React production build was verified with `npm run build`. Browser checks covered the complete walkthrough, off-topic filtering, history reopening, deletion confirmation/cancellation, the explanation page, and a 390-pixel phone layout. API tests verify actual deletion and its cascade. No automated browser test suite is included.

## Development

Run the Python server in one terminal after setup:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --reload
```

In a second terminal:

```bash
cd frontend
npm run dev
```

Vite proxies `/api` to port 8000. For the built website, run `npm run build` in `frontend` and restart Python after adding a previously missing `dist/assets` directory. Normal `python run.py` handles setup/build before starting the server.

Framework references: [React's Vite guidance](https://react.dev/learn/build-a-react-app-from-scratch), [Vite setup](https://vite.dev/guide/), and [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/).

## Submission and original design

The earlier [beginner's design guide](docs/answer-checker-guide.md) describes the plan before implementation. This README describes the working version and takes precedence for commands and current behavior. No employer data or API secrets are included; all examples are synthetic. The database, virtual environment, node_modules, logs, and environment files are ignored by Git.

This folder is prepared for a public repository. Publishing to a hosting account is a separate step; do not claim an online repository exists until it has actually been created. Review the staged files before pushing and keep local user data out of the repository.
