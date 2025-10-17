# 🚀 Quick Start - Backend Setup

## Install Dependencies

```bash
cd backend

# Install all dependencies (including new ones)
pip install -r requirements.txt
```

## Run Tests

```bash
# Run all tests
pytest test_main.py -v

# Expected output: 13 tests passing ✅
```

## Start Server Locally

```bash
# Development mode with auto-reload
python main.py

# Or with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Server will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/api/docs

## Test Authentication

```bash
# 1. Login to get token
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@neirotunes.com","password":"demo123"}'

# 2. Copy the access_token from response

# 3. Test protected endpoint
curl -X GET http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Initialize Database (Optional)

```bash
python database.py
```

This creates SQLite database with User and Track tables.

## Deploy to Railway

```bash
# 1. Login (opens browser)
railway login

# 2. Initialize project
railway init

# 3. Deploy!
railway up
```

That's it! 🎉
