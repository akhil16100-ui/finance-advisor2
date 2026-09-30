# Personal Finance Advisor Bot

A full-stack personal finance planning assistant built with Flask, SQLAlchemy, SQLite, Bootstrap, and a provider-agnostic AI/recommendation engine.

## Features

- User registration and login
- Monthly income records
- Daily/weekly/monthly expense tracking
- Expense categories
- Monthly category budgets
- Savings goals and progress
- AI-style spending analysis and actionable recommendations
- Monthly financial summary
- Dashboard charts
- Responsive Bootstrap UI
- SQLite by default; easy to switch to PostgreSQL
- Optional OpenAI-compatible AI integration through environment variables

## Project structure

```text
personal_finance_advisor_bot/
├── app/
│   ├── __init__.py
│   ├── models.py
│   ├── routes.py
│   ├── ai_engine.py
│   ├── templates/
│   └── static/
├── tests/
├── config.py
├── run.py
├── requirements.txt
├── .env.example
└── README.md
```

## Run locally

### 1. Create a virtual environment

Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS/Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
copy .env.example .env
```

On macOS/Linux:
```bash
cp .env.example .env
```

The default SQLite database is created automatically.

### 4. Start the application

```bash
python run.py
```

Open:
http://127.0.0.1:5000

## Optional AI provider

The application has a deterministic local financial advisor by default. To connect an OpenAI-compatible provider, set:

```env
AI_API_KEY=your_key
AI_API_URL=https://your-provider.example/v1/chat/completions
AI_MODEL=your-model
```

The local engine remains available as a fallback.

## Main routes

- `/` - landing page
- `/register` - registration
- `/login` - login
- `/dashboard` - financial dashboard
- `/income` - income management
- `/expenses` - expense management
- `/budgets` - category budgets
- `/goals` - savings goals
- `/reports` - monthly report
- `/insights` - AI financial insights
- `/logout` - logout

## Notes

This is an educational personal-finance application, not a regulated financial-advice service. Investment recommendations are intentionally not implemented in this starter version.
