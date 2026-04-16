@echo off
echo Starting MoneyCare Backend API...
start cmd /k "cd backend && python -m uvicorn app.main:app --reload"

echo Starting MoneyCare Frontend...
start cmd /k "cd frontend && npm run dev"

echo Done! Two new windows should have popped up running your servers.
