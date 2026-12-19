# Answer Checker: A Beginner’s Guide

A project explanation, feature specification, database design, and API guide

This guide explains a proposed project. The checker, database, and APIs described here have not been implemented. Example commands and responses show the intended behavior after implementation.

## 1. Start with the idea

Imagine a teacher gives you a paragraph and asks you to answer a question using only that paragraph. The teacher checks whether each statement in your answer comes from the paragraph. This project builds a small program that performs a simple version of that check.

The reference document is the source you trust for this task. The answer is the text you want to inspect. A claim is a statement in the answer that can be checked. Evidence is the exact part of the reference that helps check the claim.

Example reference: “The museum opens at 9 AM. Entry costs $10. Children under five enter free.”

Example answer: “The museum opens at 9 AM. The museum has free parking.”

| Claim in the answer | Verdict | Explanation |
| --- | --- | --- |
| The museum opens at 9 AM. | Supported | The reference explicitly says this. |
| The museum has free parking. | Not supported | The reference says nothing about parking. |

Not supported does not automatically mean false. The museum might have parking, but this particular reference does not establish it. The checker measures support from the supplied text, not truth across the whole world.

The user supplies an existing answer. The project does not need to generate answers, train an AI model, or search the internet.

## 2. What you actually need to submit

The original assignment asks for a small working program. A command-line interface, or CLI, is a program you run by typing a command in a terminal. That is enough for the core submission.

| Item | Core assignment | Optional expanded project |
| --- | --- | --- |
| Reference and answer inputs | Required | Also available through a web form |
| Verdict for each claim | Required | Displayed in a result table |
| Three original examples | Required | Can become sample buttons |
| One or two automated tests | Required | More tests for API and storage |
| README and public repository | Required submission material | Same requirement |
| Database | Not required | Saves previous checks |
| HTTP API | Not required | Connects browser and backend |
| Website and login | Not required | Website optional; login deferred |
| Paid AI service | Not required | Not used in this design |

Recommended order: finish the CLI and tests first. Add storage and a website only after the core works. The database and API sections below explain the larger design you asked for; they are not extra requirements imposed by the assignment.

## 3. Understand the main technical words

| Word | Beginner-friendly meaning | Example here |
| --- | --- | --- |
| Frontend | The screen a person interacts with | Two text boxes and a Check button |
| Backend | The program that processes the request | Python checks the answer |
| Function | A reusable piece of code | check_answer(reference, answer) |
| Database | Organized, saved information | Previous documents and results |
| Table | A collection of records with the same fields | The documents table |
| Row | One saved record | One reference document |
| Column | One property of a record | title or content |
| Primary key (PK) | A unique identifier for a row | document_id = 1 |
| Foreign key (FK) | A reference to a row in another table | checks.document_id points to documents |
| API | An agreed way for programs to communicate | Send text and receive results |
| Endpoint | One address exposed by an HTTP API | POST /api/checks |
| JSON | A text format for named values and lists | {"verdict": "supported"} |
| Test | Code that checks expected behavior | An exact match should be supported |

## 4. How the project works from beginning to end

In the core version, the user gives the CLI two files. The CLI reads them and calls the checking function. The function returns a list of results, and the CLI prints those results.

Core flow: Text files → CLI → Checking function → Verdicts and evidence.

In the optional web version, the user pastes the text into a form. The browser sends it to the backend through an API. The backend calls the same checking function, saves the results, and sends a response back to the browser.

Web flow: Browser form → HTTP API → Checking function → Database → Result response → Browser table.

The checking function should not depend on the website or database. This allows the same logic to work from the terminal, the website, and automated tests.

## 5. Features and verdicts

The input feature accepts plain English text. It rejects missing or whitespace-only inputs with a readable error. PDF extraction, scanned documents, and multiple languages are outside the first version.

The claim extraction feature initially treats each answer sentence as one claim. This is simple to explain, but a sentence can contain several facts. The document should describe this approximation openly.

| Verdict value | Display label | Meaning |
| --- | --- | --- |
| supported | Supported | The implemented rules find direct support. |
| partially_supported | Partially supported | An identifiable part is supported; another part is unverified. |
| not_supported | Not supported | The checker cannot establish support from this source. |

Each result includes the claim text, verdict, exact evidence when available, and a short reason. Evidence for a partially supported sentence supports only the identified portion, not the whole sentence.

Do not label a claim partially supported merely because some words overlap. Shared words can refer to different facts. “Alice paid $10” does not support “Bob paid $10.”

Contradiction is an optional fourth verdict for explicit conflicts. Until implemented, a conflicting statement can be returned as not_supported with a reason explaining the detected conflict. Off-topic statements also fit not_supported in the core version.

## 6. A simple checking approach

Deterministic means the same inputs and the same rules produce the same output. No paid AI API is needed. The following is a conservative proposed approach, not a promise of human-level language understanding.

1. Validate both texts and retain the original wording for evidence.
2. Split the answer and reference into sentences. Document the limits of simple punctuation splitting, especially decimals and abbreviations.
3. Normalize capitalization, repeated spaces, and harmless ending punctuation. Preserve numbers, names, units, and negation words.
4. Mark an answer sentence supported when its normalized text exactly matches a reference sentence.
5. For a limited mixed-claim rule, recognize a complete reference statement followed by a simple “and” addition. Mark that case partially supported and identify the unmatched addition. Do not split every occurrence of “and”; it can belong to a name or list.
6. For all other cases, return not_supported unless another explicitly documented support rule applies. Similarity can help locate a passage for review, but similarity alone is not proof.
7. Return the original claim, verdict, evidence, and reason.

Example of rule 5: reference “The library offers free Wi-Fi.” Answer “The library offers free Wi-Fi and free printing.” The first fact is supported. The extra printing claim is unverified.

This approach will miss many valid paraphrases. That is an acceptable limitation for a small demonstration when it is documented and tested. A future version can split independent facts more reliably and evaluate semantic meaning.

## 7. Three original examples and extra checks

| Case | Reference | Answer | Expected result |
| --- | --- | --- | --- |
| Supported | The library opens at 8 AM. | The library opens at 8 AM. | supported |
| Unsupported | The library opens at 8 AM. | The library offers free printing. | not_supported |
| Mixed | The library offers free Wi-Fi. | The library offers free Wi-Fi and free printing. | partially_supported |
| Conflict, optional | Entry costs $10. | Entry costs $20. | not_supported; contradicted if extension exists |
| Off topic, optional | The library opens at 8 AM. | Jupiter is a planet. | not_supported |

The off-topic statement may be true, but it is not supported by that reference. The mixed example should explain that only free Wi-Fi is supported.

## 8. Technologies and why they fit

| Technology | Purpose | Why use it here? |
| --- | --- | --- |
| Python | Checking logic and CLI | One language can handle files, rules, and tests. |
| argparse and json | CLI options and structured output | Python modules avoid extra core dependencies. |
| unittest | Automated tests | Provides a built-in test framework. |
| SQLite, optional | Save documents and checks | A local database without a separate database server. |
| FastAPI, optional | Expose HTTP endpoints | A Python API framework with validation and interactive API documentation. |
| HTML, CSS, JavaScript, optional | Browser interface | Enough for a small form and result table. |
| Git and a public Git host | Version history and submission | Reviewers can read the code and reproduce the work. |

Python’s unittest documentation describes its automated testing facilities: https://docs.python.org/3/library/unittest.html

Python’s sqlite3 documentation explains SQLite storage and its Python interface: https://docs.python.org/3/library/sqlite3.html

FastAPI’s official documentation explains API development and interactive documentation: https://fastapi.tiangolo.com/

These are development tools and libraries. FastAPI is not an external AI service. SQLite does not need a cloud account. No OpenAI, Gemini, search, payment, or email API is part of this proposal.

## 9. Database design: the small useful version

A database is useful only if you want to reopen previous checks. Without history, the core program can keep everything in memory and print the results.

For optional history, use three tables: documents, checks, and claims. Think of them as three related spreadsheets. The documents sheet stores reference text. The checks sheet stores each answer checked against a document. The claims sheet stores the individual results from that check.

### Table 1: documents

Purpose: save a reference document once so several answers can be checked against it.

| Column | Type and rule | Meaning | Example |
| --- | --- | --- | --- |
| document_id | INTEGER, PK | Unique document number | 1 |
| title | TEXT, required | Human-readable name | Museum information |
| content | TEXT, required, nonempty | Original reference text | The museum opens at 9 AM. |
| created_at | TEXT, required | UTC creation timestamp | 2026-01-01T10:00:00Z |

Store the reference as an immutable snapshot. If it changes, create a new document row. Otherwise an old result might appear to have been checked against text that did not exist at the time.

### Table 2: checks

Purpose: save one complete answer and the checker version used to evaluate it.

| Column | Type and rule | Meaning | Example |
| --- | --- | --- | --- |
| check_id | INTEGER, PK | Unique check number | 101 |
| document_id | INTEGER, FK, required | Reference used for this check | 1 |
| answer_text | TEXT, required, nonempty | Full original answer | The museum opens at 9 AM. |
| checker_version | TEXT, required | Version of checking rules | rules-v1 |
| created_at | TEXT, required | UTC completion timestamp | 2026-01-01T10:01:00Z |

There is no separate answers table in this small design. Each check owns its answer text. Checking a different answer, or rerunning with new rules, creates a new check row.

### Table 3: claims

Purpose: save one claim and its verdict within a check.

| Column | Type and rule | Meaning | Example |
| --- | --- | --- | --- |
| claim_id | INTEGER, PK | Unique result number | 1001 |
| check_id | INTEGER, FK, required | Parent check | 101 |
| claim_order | INTEGER, positive | Original position in answer | 1 |
| claim_text | TEXT, required | Original sentence checked | The museum opens at 9 AM. |
| verdict | TEXT, allowed values only | Machine-readable outcome | supported |
| evidence_text | TEXT, nullable | Exact reference excerpt | The museum opens at 9 AM. |
| reason | TEXT, required | Explanation of verdict | Direct sentence match. |

Nullable means a field can have no value. An unsupported claim can have evidence_text = null. Null means no evidence was stored; it is different from the literal word “null.”

Add a UNIQUE constraint on (check_id, claim_order). This prevents two result rows from claiming the same position within one answer. Restrict verdict to the three core values, adding contradicted only if that extension is implemented.

### Connections between the tables

documents (1) → (many) checks (1) → (many) claims

Read this as: one reference document can have many checks, and one check can have many claim results. Each check belongs to exactly one document. Each claim belongs to exactly one check.

| Connection | Foreign key | Plain explanation |
| --- | --- | --- |
| documents → checks | checks.document_id → documents.document_id | Which reference was used for this answer? |
| checks → claims | claims.check_id → checks.check_id | Which answer-check produced this claim result? |

We do not repeat document_id in claims. A claim can reach its reference through its parent check. This avoids storing the same relationship twice and accidentally assigning a claim to the wrong document.

### Example connected records

| Table | Example row |
| --- | --- |
| documents | document_id: 1; title: Museum; content: The museum opens at 9 AM. |
| checks | check_id: 101; document_id: 1; answer_text: The museum opens at 9 AM. Parking is free. |
| claims | claim_id: 1001; check_id: 101; claim_order: 1; verdict: supported |
| claims | claim_id: 1002; check_id: 101; claim_order: 2; verdict: not_supported |

To show check 101, load its checks row, follow document_id = 1 to the reference, and load claims whose check_id = 101 ordered by claim_order. That produces the original answer and its two results.

### Storage rules

Enable SQLite foreign-key enforcement on each connection. Save a check and all its claims in one transaction: either all the rows are saved or none are. This prevents a half-saved result from appearing complete.

Index checks.document_id for document history. The unique index on (check_id, claim_order) also supports retrieving claims in answer order. Use parameterized SQL when passing text into queries.

Deleting a check should delete its claim rows through ON DELETE CASCADE. Keep document deletion restricted while checks refer to it; no document-delete endpoint is proposed in the initial API. Do not store summary counts separately, because they can be calculated from claims and could otherwise drift out of sync.

## 10. Optional required-fact tables

Missing facts are different from unsupported claims. An unsupported claim is something the answer says without evidence. A missing fact is something the answer was expected to say but omitted.

Example: the reference includes opening time and entry price. The user requires both. An answer giving only the opening time has omitted the entry price, even if its one claim is supported.

Only add the following tables if you implement this extension. Let the user provide the required facts; automatically deciding what is required is a separate problem.

| Table | Columns | Purpose |
| --- | --- | --- |
| required_facts | required_fact_id PK; document_id FK; fact_text TEXT | Required facts attached to a reference |
| fact_checks | check_id FK; required_fact_id FK; status TEXT; reason TEXT | Whether a required fact is covered by an answer |

Connections: documents has many required_facts. checks has many fact_checks. required_facts also has many fact_checks, because the same fact can be evaluated against several answers. Together, (check_id, required_fact_id) forms the primary key of fact_checks.

Allowed coverage statuses are covered, missing, and uncertain. The backend must verify that the fact and the check belong to the same document. Simple foreign keys to both tables alone do not enforce this shared-document rule.

Keep required facts immutable once evaluated. The fact_checks rows record which facts were checked at that time; a newly added fact does not retroactively change earlier results.

## 11. APIs: what they are and why we need them

An API is a contract between two programs. In a website, the browser asks the backend to perform an action. The backend responds with structured data. A useful analogy is an order form: it specifies what you want and what information you must supply.

There are two different interfaces in this design. The core has a Python function called directly by the CLI. The optional website has HTTP endpoints called over a local network connection. Neither requires an external AI API.

Proposed core function: check_answer(reference_text, answer_text) returns a result object containing a claims list. It should validate inputs and perform no database writes itself.

For the optional website, use /api as the common endpoint prefix. POST creates or processes something, GET reads something, and DELETE removes something. A path such as /api/checks/101 means the resource with ID 101; the number is not fixed for every request.

### Proposed endpoint list

| Method and path | Input | Output and purpose |
| --- | --- | --- |
| POST /api/documents | title, content | 201 with document_id; save a reference |
| GET /api/documents/{document_id} | ID in URL | 200 with reference details; reopen a document |
| POST /api/checks | document_id, answer_text | 201 with check and claim results; run and save a check |
| GET /api/checks/{check_id} | ID in URL | 200 with the stored result; reopen a check |
| GET /api/checks?document_id=1&limit=20&offset=0 | Filter and page options | 200 with check summaries; show history |
| DELETE /api/checks/{check_id} | ID in URL | 204 with no response body; remove a check and its claims |

These are proposed application endpoints, not APIs that already exist. They are not third-party services. Database queries happen inside the backend and should not be issued directly by browser code.

### Example: save a document

The browser sends POST /api/documents with this JSON body:

```json
{
  "title": "Museum information",
  "content": "The museum opens at 9 AM. Entry costs $10."
}
```

The backend saves the row and returns HTTP 201:

```json
{
  "document_id": 1,
  "title": "Museum information"
}
```

The returned ID is the connection between this step and the next. It means the browser can refer to the saved document without sending the full reference again.

### Example: check an answer

The browser sends POST /api/checks:

```json
{
  "document_id": 1,
  "answer_text": "The museum opens at 9 AM. Parking is free."
}
```

The backend loads document 1, runs the checking function, saves one checks row and two claims rows, and returns HTTP 201:

```json
{
  "check_id": 101,
  "document_id": 1,
  "checker_version": "rules-v1",
  "summary": {
    "total": 2,
    "supported": 1,
    "partially_supported": 0,
    "not_supported": 1
  },
  "claims": [
    {
      "claim_order": 1,
      "claim_text": "The museum opens at 9 AM.",
      "verdict": "supported",
      "evidence_text": "The museum opens at 9 AM.",
      "reason": "Direct sentence match."
    },
    {
      "claim_order": 2,
      "claim_text": "Parking is free.",
      "verdict": "not_supported",
      "evidence_text": null,
      "reason": "No supporting statement was found."
    }
  ]
}
```

GET /api/checks/101 returns the same stored result structure. GET /api/checks returns a list of summaries, using the limit and offset values to retrieve a manageable page of results. Proposed limits: default 20 records, maximum 100, and offset zero or greater.

### Errors and input rules

| Situation | Proposed HTTP status | User-facing behavior |
| --- | --- | --- |
| Document or check ID does not exist | 404 | Explain that the item was not found. |
| Missing field, wrong type, or empty text | 422 | Identify the field that needs correction. |
| Text exceeds the proposed field limit | 422 | Ask for a shorter input. |
| Unexpected server or storage failure | 500 | Show a generic failure message and allow retry. |

Proposed limits for this small synchronous app: reference up to 50,000 characters, answer up to 10,000 characters, and title up to 200 characters. These are design choices to keep processing manageable, not limits from the assignment. Reject whitespace-only values and invalid IDs. Use a consistent error response and keep internal traceback details out of browser messages.

The initial web design is a local, single-user application. Publishing source code in a public repository does not mean deploying a public API. A shared deployment would need authentication and per-user access controls before storing private documents.

## 12. What the optional website would show

Keep the website to one main screen. At the top, show a reference title field, a large reference text box, and a large answer text box. Below them, show a Check answer button and an area for validation messages.

When clicked, disable the button while processing. Save the reference if it has not already been saved, then submit the answer with that document ID. When results return, display a table containing claim, verdict, evidence, and explanation.

Use text labels as well as colors. A green supported row and an amber partial row should remain understandable to someone who cannot distinguish their colors. A small history list can reopen saved checks through GET /api/checks/{check_id}.

Changing a saved reference should create a new document snapshot. Changing only the answer should create a new check under the existing document. Display failures near the form and preserve the typed text so the user can retry.

## 13. Files, commands, and tests

The proposed core files are small enough to understand separately.

| File or folder | Responsibility |
| --- | --- |
| checker.py | Claim extraction, matching rules, and result creation |
| cli.py | Read file arguments, call checker, print results |
| examples/ | Three original reference/answer pairs |
| tests/test_checker.py | Expected verdicts and input-validation tests |
| README.md | Setup, commands, approach, examples, limitations |
| .gitignore | Exclude temporary files, local databases, and secrets |
| api.py, optional | HTTP routes and request validation |
| database.py, optional | Database connection and persistence functions |
| schema.sql, optional | Table definitions and constraints |
| static/, optional | Browser HTML, CSS, and JavaScript |

After implementation, a proposed run command is:

```text
python cli.py --reference examples/reference.txt --answer examples/answer.txt
```

The core can use Python’s standard library, so no paid account or API key is needed. An optional FastAPI web version would require its own dependency setup, documented separately.

The proposed test command is:

```text
python -m unittest discover -s tests
```

Test 1 should run all three original cases and assert the expected verdict, evidence behavior, and claim order. A test is useful because it checks that later changes do not silently break behavior that already worked.

Test 2 should submit an empty reference and an empty answer separately and assert a readable validation failure. Add a changed-number and a negation case if time permits: neither should be marked supported by word overlap.

If storage is added, test that deleting a check removes its claims and that a failed write does not leave a partial result. If APIs are added, test document creation followed by checking, retrieval, and an unknown-ID response.

These are planned tests. No checker tests have been run as part of preparing this documentation.

## 14. Suggested one-hour implementation plan

| Time | Work | Concrete outcome |
| --- | --- | --- |
| First 10 minutes | Define verdicts and write examples | Three input/output expectations |
| Next 20 minutes | Build checker and CLI | One command prints claim verdicts |
| Next 10 minutes | Write and run tests | Examples and validation checked |
| Next 15 minutes | Write README and inspect edge cases | Honest explanation and limitations |
| Final 5 minutes | Review repository and publish | Public source with no secrets |

Treat this as a rough planning aid, not a deadline guarantee. Skip the web app and database during this first hour. If implementation takes longer, submit the functioning core and clearly describe what remains unfinished.

Before publishing, use only your own synthetic examples or documents you have permission to share. Exclude local database files, credentials, environment files, and employer code from the repository.

## 15. Where the checker will get things wrong

| Problem | Example | Likely limitation |
| --- | --- | --- |
| Paraphrase | “Admission is free” versus “There is no entry fee” | Exact matching misses valid support. |
| Pronouns | “It opens at nine” | The program may not know what “it” refers to. |
| Negation | “Parking is available” versus “Parking is not available” | Similar words can express opposite facts. |
| Numbers and units | “10 dollars” versus “10 euros” | Matching the number alone is insufficient. |
| Several facts together | “Wi-Fi and printing are free” | Sentence-level verdicts can hide mixed support. |
| Combined evidence | A conclusion needs two reference sentences | Single-sentence matching may miss it. |
| Quantifiers | “Some branches open Sunday” versus “All branches open Sunday” | Small wording changes alter the claim. |
| Bad source information | Reference itself is incorrect | Support does not establish real-world truth. |

Do not present a word-similarity score as a confidence percentage or claim the tool detects every hallucination. It is a limited reference checker with documented rules.

One improvement to describe in the submission: “I would split sentences into independent factual claims more reliably, so a supported fact and an unsupported addition receive separate verdicts.” Evaluate that improvement on examples beyond the original three.

## 16. Final checklist and how to explain your project

For the core submission, verify that the program accepts two texts, produces a verdict per extracted claim, includes three original cases, and passes its tests. The README must contain the actual run command, setup requirements, checking rules, known limitations, and one improvement you would make.

Database tables and web endpoints count as implemented only when code exists and their behavior has been checked. A design document by itself is not a working submission. Keep the public repository description honest about what is finished.

You can explain the project like this: “My program compares an answer with a supplied reference. It splits the answer into statements, checks each statement using simple rules, and returns a verdict with evidence and an explanation. It runs locally without a paid AI API. Its main limitation is understanding paraphrases and sentences with several facts.”

For learning, read sections 1–7 first. Read sections 9–10 to understand the database connections. Read section 11 to understand how a browser communicates with the backend. Use sections 13–16 when you are ready to implement and submit the project.
