# Deployment Guide

This project is best deployed in a simple academic setup:

- Frontend on `Vercel`
- Backend on `Render`

## 1. Push Project to GitHub

```bash
git init
git add .
git commit -m "Initial Money Care project"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```

## 2. Deploy Backend on Render

Create a new Render web service.

### Settings
- Root Directory: `backend`
- Environment: `Python`
- Build Command:

```bash
pip install -r requirements.txt
```

- Start Command:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### Environment Variables

```env
OPENAI_API_KEY=your_openai_key
OPENAI_MODEL=gpt-4o-mini
DATABASE_PATH=moneycare.db
```

### Important Note About ML Models

- The repository does not store trained `.joblib` model binaries.
- After deployment, open the app and click `Train ML Models` once before running the first ML-backed checkup.
- If you prefer backend-side training, call:

```bash
python -c "from app.services.ml_pipeline import train_models; print(train_models())"
```

## 3. Deploy Frontend on Vercel

Create a Vercel project using the `frontend` folder.

### Root Directory
- `frontend`

### Environment Variable

```env
VITE_API_BASE=https://your-render-backend-url.onrender.com
```

## 4. Final Demo URLs

Frontend:
- `https://your-project.vercel.app/#/setup`

Backend health:
- `https://your-backend.onrender.com/health`

## 5. Best Academic Demo Setup

For professors, you usually only need:

- GitHub repository
- screenshots
- optional live demo link

You do not need full production-grade deployment unless specifically required.
