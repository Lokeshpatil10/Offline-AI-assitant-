# User guide

This guide describes the current, implemented behaviour of the Private AI
Knowledge Assistant. For design details see `architecture.md`; for setup
commands see the top-level `README.md`.

## 1. Install and run

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
ollama pull qwen2.5:1.5b        # a small model for limited hardware
streamlit run app/main.py
```

The first run downloads the local embedding model (`all-MiniLM-L6-v2`) from
Hugging Face. After that, processing, retrieval, and generation run locally.

## 2. Sign in

Accounts are stored locally in `data/auth.db`. On first run an administrator
is created automatically:

- Username: `ADMIN_USERNAME` from `.env` (default `admin`).
- Password: `ADMIN_PASSWORD` from `.env`; if it is empty, a random password
  is generated and displayed once in the app. Set `ADMIN_PASSWORD` before the
  first run if you want predictable credentials.

Passwords are stored only as salted PBKDF2-SHA256 hashes. Failed and
successful logins are recorded in the audit log.

## 3. Roles

| Role | Can do |
|------|--------|
| `member` | View and search documents in the workspaces they belong to; ask questions |
| `admin` | Everything a member can, plus: manage users and roles, create/delete workspaces, assign members and documents, add/delete documents, view the audit log |

Permissions are enforced in the service layer (`app/auth/access.py`), not by
hiding buttons, and the backend never trusts a role sent by the client.

## 4. Workspaces and document access

A **workspace** is a named set of documents plus the member accounts allowed
to use them.

- A member sees and can search **only** documents in workspaces they belong to.
- A member with no workspace assignment sees no documents and gets an honest
  "not found" for every question.
- An admin always sees all documents.
- A document can be in more than one workspace.

Assign documents and members on the **Admin → Workspaces** tab.

## 5. Manage documents (admin)

On the **Documents** tab:

- Upload one or more PDFs. Files are validated (extension, PDF header, size),
  text is extracted per page, chunked, embedded, and stored.
- Duplicate files (identical content hash) are rejected instead of re-indexed.
- Image-only/scanned PDFs without a text layer are rejected with a clear
  message rather than silently producing nothing.

Delete a document to remove its record, stored copy, and vector entries.

## 6. Ask questions

On the **Ask** tab:

1. Select which of *your* documents to search (the answer is scoped to that
   selection *and* to your workspaces).
2. Ask a question. The app retrieves the closest chunks, drops any below the
   similarity threshold (`MIN_CHUNK_SIMILARITY`), and asks the local model to
   answer **only** from that context.
3. Sources are shown as expanders, with document name, page number, and a
   similarity score. Citation markers `[n]` in the answer map to those real
   chunks — they are never fabricated.
4. The **Retrieval inspection** panel lists every ranked chunk and marks which
   ones passed the threshold, even when the answer is "not found".

If the information is not in the selected documents, the assistant replies
that it could not find it rather than guessing.

## 7. Interpreting answers

- A **not found** reply means the retrieved context did not support an answer
  (or nothing passed the relevance gate). This is intended behaviour.
- Citation coverage depends on the local model following the citation
  instruction. Smaller models (e.g. `qwen2.5:1.5b`) sometimes omit markers;
  in that case the app still attaches the actual retrieved chunks as sources,
  so you can verify the answer yourself.
- No claim of "zero hallucinations" is made. Grounding reduces unsupported
  answers; it does not prove correctness. Always check the cited sources.

## 8. Audit log (admin)

**Admin → Audit log** shows recent actions: login/logout, user creation, role
changes, workspace and membership changes, document ingest/delete, and every
question asked.

## 9. Configuration

All settings live in `.env` (see `.env.example`): paths, Ollama URL/model and
generation options, embedding model, chunking and retrieval parameters, the
similarity threshold, upload limit, log level, and first-run admin
credentials. The model and provider stay configurable — nothing is hard-coded
to one model.
