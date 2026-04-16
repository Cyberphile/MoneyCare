# Money Care

Money Care is an AI + ML financial health checkup system built as a fintech-style major project. It analyzes a user's financial profile, transaction behavior, goals, and risk signals to generate personalized financial guidance.

## What the Project Does

- calculates a financial health score
- predicts risk level using ML
- explains why the score is high or low
- recommends budgeting, debt, savings, and goal strategies
- suggests government schemes and investment options
- provides chatbot-based financial guidance
- shows analytics dashboards and downloadable reports

## Architecture

The project uses a hybrid architecture:

- `Rule-based scoring` for transparency
- `Machine learning` for predictive modeling
- `LLM-based assistant` for conversational advice

## Tech Stack

### Frontend
- React
- Vite
- Recharts
- jsPDF

### Backend
- Python
- FastAPI
- Pydantic
- Uvicorn

### ML / AI
- scikit-learn
- RandomForestClassifier
- RandomForestRegressor
- OpenAI API

### Data
- SQLite
- synthetic dataset
- real-world credit-risk dataset support

## Project Structure

- `backend/` - APIs, ML, analytics, datasets
- `frontend/` - React UI
- `docs/` - architecture and submission docs
- `artifacts/` - generated outputs

## Run Locally

### Backend
```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open:

- `http://localhost:5173/#/setup`
- `http://localhost:5173/#/dashboard`
- `http://localhost:5173/#/assistant`

## ML Model Files

- Trained `.joblib` model binaries are intentionally not stored in Git.
- After cloning or deploying the project, generate fresh models by using the UI button `Train ML Models`.
- You can also train from the backend with:

```bash
cd backend
python -c "from app.services.ml_pipeline import train_models; print(train_models())"
```

## Environment Variables

Create `backend/.env`:

```env
OPENAI_API_KEY=your_openai_key
OPENAI_MODEL=gpt-4o-mini
```

Optional frontend env for deployment:

```env
VITE_API_BASE=https://your-backend-url.onrender.com
```

## Datasets

### Synthetic dataset
- `backend/data/synthetic_financial_dataset.csv`
- `backend/data/synthetic_financial_dataset.xlsx`

### Real-world dataset
- UCI Default of Credit Card Clients

Place one of these files into `backend/data/`:

- `default of credit card clients.xls`
- `default_of_credit_card_clients.xls`
- `default_of_credit_card_clients.xlsx`
- `default_of_credit_card_clients.csv`
- `UCI_Credit_Card.csv`

## Deployment

Recommended simple academic deployment:

- Frontend: Vercel
- Backend: Render

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

## Notes

- SQLite is fine for demo and academic use.
- Hybrid training supports both synthetic and real-world data.
- Chatbot uses OpenAI when configured and safely falls back when needed.
