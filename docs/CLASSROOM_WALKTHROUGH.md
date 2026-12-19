# Presenting SourceCheck in class

## What your finished project does

SourceCheck is a website that checks whether an answer is supported by a reference. You supply both pieces of text. The app explains which sentences match the source, which contain an unsupported addition, which conflict with it, and which cannot be verified. It also checks facts you explicitly require the answer to include.

It does not write an answer for you or search the internet. It uses simple Python rules that you can explain to your teacher. React is the frontend, FastAPI is the Python backend, and SQLite stores the history.

## Start before your presentation

Open the project folder in a terminal and run:

```text
python run.py
```

On the first run, dependencies are downloaded, so do this before class while you have internet. Open http://127.0.0.1:8000 in a browser. Leave the terminal running. The checker works locally after setup.

## A five-minute presentation script

### Minute 1: Explain the problem

Say: “AI answers can include information that was not present in the source. My project compares an answer with a reference and explains the evidence for each claim.”

Show the reference box. Explain that this is the document you trust for the comparison. Show the answer box. Explain that this is the response you want to review. A claim is a statement, such as “Entry costs $20.”

### Minute 2: Run the museum example

Use the default sample, or choose Complete walkthrough from Try an example. The reference says the museum opens at 9 AM, entry costs $10, and children under five enter free.

Click Check answer. Explain the results using this table:

| Claim | Result | What you say |
| --- | --- | --- |
| The museum opens at 9 AM. | Supported | This sentence directly matches the source. |
| Entry costs $20. | Contradicted | The same statement in the source says $10. This is an apparent conflict. |
| Children under five enter free and receive a gift. | Partially supported | Free entry is supported, but the gift is unverified. |
| Jupiter is a planet. | Not supported, possibly off topic | The reference contains no evidence for this statement. |

Point to the reference passage and reason under each result. Say: “The app explains its verdict instead of only displaying a score.”

### Minute 3: Show missing facts and history

Expand Required facts above the button. It contains two facts: opening time and the correct entry price. In the results, the opening time is covered. The correct price is missing because the answer provided a conflicting price.

Say: “An unsupported claim is something the answer says without evidence. A missing fact is something the answer was expected to include but did not correctly provide.”

Open Check history, then click Open beside the saved check. Explain that SQLite saves the original reference, answer, and results, so you can review them later. Show Export JSON if your teacher asks how another program can use the result. Deletion asks for confirmation and retains the source document.

### Minute 4: Explain what happens behind the screen

1. React holds the text you type and sends a request when you click Check answer.
2. The backend validates the fields and saves the reference snapshot.
3. The browser receives a document ID and sends the answer with that ID.
4. Python splits the answer into sentences and evaluates each sentence.
5. SQLite saves the check, claim results, and required-fact coverage together.
6. The API returns JSON, and React displays it as cards and badges.

An API is simply the agreed way the frontend and backend exchange information. POST /api/documents saves the source. POST /api/checks runs a check. GET /api/checks retrieves history.

### Minute 5: Explain your tests and limitations

Say: “I checked the original examples, input errors, conflicting numbers, negation, database relationships, saving, reopening, and deletion. The tests use temporary databases, so they do not delete real history.”

Show this command on Windows:

```text
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Explain a limitation: “The rules can miss paraphrases. ‘Admission is free’ and ‘There is no entry fee’ mean similar things, but direct matching may not recognize that. Not supported does not automatically mean false.”

Finish with the improvement you would make: “I would split sentences into separate factual claims more reliably, then test with more varied examples.”

## Which tables are connected?

| Table | What it stores | Connection |
| --- | --- | --- |
| documents | Reference title and original text | One document can have many checks and required facts. |
| checks | Full answer, rule version, time, and document ID | Each check points to one document. |
| claims | Each sentence, verdict, evidence, and reason | Each claim points to one check. |
| required_facts | Facts you expect an answer to include | Each fact points to one document. |
| fact_checks | Covered, missing, or uncertain result for a required fact | Connects one check and one required fact. |

Example: document 1 is the museum reference. Check 1 is an answer checked against it. Four claims belong to check 1. The same reference can be reused for another answer, creating check 2 without changing the old result.

Changing the reference creates a new snapshot. This matters because an old check should still show exactly the source it used. The reference text is not silently overwritten.

## If your teacher asks about Python classes

A class groups related data and behavior together. This project has two main application classes:

| Class | File | Simple explanation |
| --- | --- | --- |
| ReferenceIndex | backend/checker.py | Prepares sentence lookups and vocabulary once, so the checker does not reprocess the whole reference for every claim. |
| Database | backend/database.py | Opens database connections and provides methods to save, retrieve, list, and delete records. |

The API also has DocumentInput and CheckInput classes. These describe the expected input fields and validate their types and limits. The tests use CheckerTests and ApiTests classes to organize automated checks.

The central checking function is check_answer(reference_text, answer_text, required_facts). A function performs a task; it does not have to be inside a class. Keeping this function independent of React and SQLite lets the CLI and website reuse the same checking logic.

## Questions you may be asked

| Question | Answer |
| --- | --- |
| Are you using ChatGPT or another paid API? | No. The runtime uses deterministic local rules. Codex helped develop the project. |
| Why React? | It manages input state, results, filters, and screen updates in the browser. |
| Why Python? | It keeps the text-processing rules, API, CLI, and tests in one readable language. |
| Why FastAPI? | It exposes HTTP endpoints, validates request fields, and provides API documentation. |
| Why SQLite? | It saves local history without requiring a separate database server. |
| Does a supported verdict mean the claim is true? | It means the reference supports the statement according to these rules. The reference itself can be wrong. |
| Why is a correct paraphrase sometimes unsupported? | The rules focus on direct matches. Language understanding is a known limitation. |
| What happens when the backend is unavailable? | The page shows an error and preserves the typed inputs for retry. |
| Does deleting a check delete its reference? | No. Its result rows are deleted, but the reference and required facts remain. |
| Can many users use it publicly? | This version is local and single-user. Shared hosting would need authentication and access controls. |

## Files to show during a code explanation

Start with backend/checker.py, then show backend/api.py, backend/schema.sql, and frontend/src/main.jsx. Finally, show tests/test_checker.py and tests/test_api.py. The README explains installation, endpoints, limitations, and the repository layout.

Your first goal in class is to show a working flow and explain it clearly. You do not need to read every line of code aloud.
