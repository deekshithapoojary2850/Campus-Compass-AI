"""Local hackathon authentication: PBKDF2 password hashes and HMAC signed tokens."""
from pathlib import Path
import base64, hashlib, hmac, json, os, secrets, time
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

BASE = Path(__file__).resolve().parent
USERS_FILE = BASE / "users.json"
SECRET_FILE = BASE / ".auth_secret"
if not SECRET_FILE.exists():
    SECRET_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
SECRET = SECRET_FILE.read_text(encoding="utf-8").strip().encode()
security = HTTPBearer(auto_error=False)

def _users():
    try: return json.loads(USERS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError): return {}

def _save(users): USERS_FILE.write_text(json.dumps(users, indent=2), encoding="utf-8")
def _b64(data): return base64.urlsafe_b64encode(data).decode().rstrip("=")
def _unb64(data): return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
def _hash(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240000)
    return _b64(salt) + "$" + _b64(digest)
def _verify(password, encoded):
    try:
        salt, expected = encoded.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), _unb64(salt), 240000)
        return hmac.compare_digest(_b64(actual), expected)
    except Exception: return False
def create_user(name, email, password):
    users = _users(); key = email.strip().lower()
    if key in users: raise HTTPException(409, "An account with this email already exists.")
    users[key] = {"name": name.strip(), "email": key, "password_hash": _hash(password), "created_at": int(time.time())}
    _save(users)
    return {"name": users[key]["name"], "email": key}
def authenticate(email, password):
    user = _users().get(email.strip().lower())
    if not user or not _verify(password, user["password_hash"]): raise HTTPException(401, "Incorrect email or password.")
    return {"name": user["name"], "email": user["email"]}
def issue_token(user):
    payload = _b64(json.dumps({"sub": user["email"], "name": user["name"], "exp": int(time.time()) + 60*60*24*7}, separators=(",", ":")).encode())
    signature = _b64(hmac.new(SECRET, payload.encode(), hashlib.sha256).digest())
    return payload + "." + signature
def current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials or credentials.scheme.lower() != "bearer": raise HTTPException(401, "Please log in to continue.")
    try:
        payload, signature = credentials.credentials.split(".", 1)
        expected = _b64(hmac.new(SECRET, payload.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected): raise ValueError()
        data = json.loads(_unb64(payload))
        if data.get("exp", 0) < time.time(): raise ValueError()
        user = _users().get(data.get("sub", ""))
        if not user: raise ValueError()
        return {"name": user["name"], "email": user["email"]}
    except Exception: raise HTTPException(401, "Your session expired. Please log in again.")
