# Campus Compass AI — Integrated Student Portal

A forest-green and cream college knowledge assistant with student registration/login, PDF knowledge-base upload, and evidence-grounded question answering.

## Features
- Student registration and login with PBKDF2 password hashing and signed 7-day bearer sessions.
- Login-protected dashboard, question answering, document upload/list/delete, and statistics.
- Original green-and-cream dashboard layout retained; responsive login/register screen added.
- Upload text-based PDFs up to 20 MB; extract text with page numbers, chunk, and index.
- TF-IDF retrieval with extractive answers and supporting document/page citations.
- Not-found response when uploaded documents do not contain evidence.
- Backend health indicator, dashboard stats, loading/error states, quick questions, and browser-local question history.
- Uploaded PDFs and metadata persist in `backend/uploads`; search index rebuilds at startup.

## Windows setup
Extract the ZIP and open the project folder in VS Code. Use two terminals.

### Terminal 1 — backend
```bat
cd backend
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Terminal 2 — frontend (from project root)
```bat
cd frontend
python -m http.server 5500
```
Open **http://127.0.0.1:5500/login.html**. Create an account, then sign in. Keep both terminals running. Do not open HTML files directly using `file://`.

API docs: http://127.0.0.1:8000/docs

## Tests
From `backend` with its virtual environment activated:
```bat
python test_retrieval.py
python test_response_builder.py
python test_evaluation.py
```

## Important security and scope notes
- This is a local hackathon/demo authentication implementation, not a production identity platform. It uses standard-library PBKDF2-HMAC password hashing, a random local signing secret, and expiring HMAC-signed bearer tokens. Keep `backend/.auth_secret` private and back it up with `backend/users.json`; deleting the secret invalidates active sessions.
- The uploaded college documents currently form a **shared campus knowledge base** for logged-in users, not separate per-student private libraries. Authentication protects access to the app/API but does not provide per-user document isolation.
- For public deployment, use HTTPS, a production database, rate limiting, email verification/password reset, strict CORS origins, and per-user/role-based access controls.
- TF-IDF is retrieval, not a generative LLM. Scanned/image-only PDFs need OCR.
- Accounts and PDFs are stored locally on the machine running the backend.
