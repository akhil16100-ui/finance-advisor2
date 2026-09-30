import json
import requests
from collections import defaultdict
from datetime import date
from flask import current_app

ESSENTIAL_CATEGORIES = {
    "rent", "housing", "food", "groceries", "transport", "utilities",
    "healthcare", "education", "insurance"
}

def analyze_finances(incomes, expenses, budgets, goals):
    income_total = sum(x.amount for x in incomes)
    expense_total = sum(x.amount for x in expenses)
    savings = income_total - expense_total

    category_spend = defaultdict(float)
    for expense in expenses:
        category_spend[expense.category.lower()] += expense.amount

    budget_map = {b.category.lower(): b.limit_amount for b in budgets}
    alerts = []
    recommendations = []

    for category, spent in sorted(category_spend.items(), key=lambda x: x[1], reverse=True):
        limit = budget_map.get(category)
        if limit and spent > limit:
            alerts.append(
                f"{category.title()} is over budget by {spent - limit:.2f}."
            )
            recommendations.append(
                f"Review {category.title()} spending and target a reduction of "
                f"{min(spent - limit, spent * 0.15):.2f} next month."
            )

    if income_total > 0:
        savings_rate = savings / income_total * 100
    else:
        savings_rate = 0

    discretionary = sum(
        amount for category, amount in category_spend.items()
        if category not in ESSENTIAL_CATEGORIES
    )

    if savings < 0:
        alerts.append("Expenses exceed recorded income for this period.")
        recommendations.append(
            "Create a short-term spending cap and prioritize essential expenses."
        )
    elif savings_rate < 10:
        recommendations.append(
            "Your current savings rate is below 10%. Consider automating a small "
            "transfer immediately after income is received."
        )
    elif savings_rate >= 20:
        recommendations.append(
            "Your savings rate is at least 20%. Consider directing part of the surplus "
            "toward clearly defined savings goals."
        )

    if discretionary > 0:
        recommendations.append(
            f"Discretionary spending totals {discretionary:.2f}; review the largest "
            "non-essential category before the next month."
        )

    if goals:
        for goal in goals:
            remaining = max(goal.target_amount - goal.current_amount, 0)
            if remaining > 0:
                recommendations.append(
                    f"Goal '{goal.name}' needs {remaining:.2f} more to reach its target."
                )

    return {
        "income": round(income_total, 2),
        "expenses": round(expense_total, 2),
        "savings": round(savings, 2),
        "savings_rate": round(savings_rate, 1),
        "category_spend": dict(category_spend),
        "alerts": alerts,
        "recommendations": recommendations[:8],
    }

def external_ai_summary(analysis):
    api_key = current_app.config.get("AI_API_KEY")
    api_url = current_app.config.get("AI_API_URL")
    model = current_app.config.get("AI_MODEL")

    if not (api_key and api_url and model):
        return None

    prompt = (
        "Act as a personal finance analysis assistant. Use the supplied financial "
        "summary to produce concise, practical budgeting observations. Do not provide "
        "regulated investment advice. Clearly distinguish observations from suggestions.\n\n"
        + json.dumps(analysis, indent=2)
    )

    try:
        response = requests.post(
            api_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are a careful personal finance assistant."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
            },
            timeout=20,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except Exception:
        return None
