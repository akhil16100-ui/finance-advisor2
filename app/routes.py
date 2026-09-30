from datetime import date, datetime
from collections import defaultdict
from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import func

from . import db
from .models import User, Income, Expense, Budget, SavingsGoal
from .ai_engine import analyze_finances, external_ai_summary

main_bp = Blueprint("main", __name__)
auth_bp = Blueprint("auth", __name__)

@main_bp.app_context_processor
def inject_now():
    return {"now": date.today().isoformat()}

CATEGORIES = [
    "Rent", "Food", "Groceries", "Transport", "Utilities", "Healthcare",
    "Education", "Entertainment", "Shopping", "Insurance", "Subscriptions",
    "Travel", "Other"
]

def current_month():
    return date.today().strftime("%Y-%m")

def month_expenses(month):
    start = datetime.strptime(month + "-01", "%Y-%m-%d").date()
    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)
    return Expense.query.filter(
        Expense.user_id == current_user.id,
        Expense.expense_date >= start,
        Expense.expense_date < end
    ).all()

def month_incomes(month):
    start = datetime.strptime(month + "-01", "%Y-%m-%d").date()
    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)
    return Income.query.filter(
        Income.user_id == current_user.id,
        Income.income_date >= start,
        Income.income_date < end
    ).all()

@main_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
            return redirect(url_for("auth.register"))
        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "danger")
            return redirect(url_for("auth.register"))
        user = User(name=name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Account created successfully.", "success")
        return redirect(url_for("main.dashboard"))
    return render_template("register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("main.dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.index"))

@main_bp.route("/dashboard")
@login_required
def dashboard():
    month = request.args.get("month", current_month())
    incomes = month_incomes(month)
    expenses = month_expenses(month)
    budgets = Budget.query.filter_by(user_id=current_user.id, month=month).all()
    goals = SavingsGoal.query.filter_by(user_id=current_user.id).all()
    analysis = analyze_finances(incomes, expenses, budgets, goals)

    categories = list(analysis["category_spend"].keys())
    values = [analysis["category_spend"][x] for x in categories]
    return render_template(
        "dashboard.html",
        month=month,
        analysis=analysis,
        categories=categories,
        values=values,
        goals=goals,
        recent_expenses=Expense.query.filter_by(user_id=current_user.id)
            .order_by(Expense.expense_date.desc(), Expense.id.desc()).limit(8).all()
    )

@main_bp.route("/income", methods=["GET", "POST"])
@login_required
def income():
    if request.method == "POST":
        item = Income(
            user_id=current_user.id,
            source=request.form["source"].strip(),
            amount=float(request.form["amount"]),
            income_date=datetime.strptime(request.form["income_date"], "%Y-%m-%d").date(),
            notes=request.form.get("notes", "").strip()
        )
        db.session.add(item)
        db.session.commit()
        flash("Income added.", "success")
        return redirect(url_for("main.income"))
    items = Income.query.filter_by(user_id=current_user.id).order_by(Income.income_date.desc()).all()
    return render_template("income.html", items=items)

@main_bp.route("/income/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_income(item_id):
    item = Income.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("Income deleted.", "success")
    return redirect(url_for("main.income"))

@main_bp.route("/expenses", methods=["GET", "POST"])
@login_required
def expenses():
    if request.method == "POST":
        item = Expense(
            user_id=current_user.id,
            category=request.form["category"],
            description=request.form["description"].strip(),
            amount=float(request.form["amount"]),
            expense_date=datetime.strptime(request.form["expense_date"], "%Y-%m-%d").date()
        )
        db.session.add(item)
        db.session.commit()
        flash("Expense added.", "success")
        return redirect(url_for("main.expenses"))
    items = Expense.query.filter_by(user_id=current_user.id).order_by(
        Expense.expense_date.desc(), Expense.id.desc()
    ).all()
    return render_template("expenses.html", items=items, categories=CATEGORIES)

@main_bp.route("/expenses/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_expense(item_id):
    item = Expense.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("Expense deleted.", "success")
    return redirect(url_for("main.expenses"))

@main_bp.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():
    month = request.args.get("month", current_month())
    if request.method == "POST":
        month = request.form["month"]
        category = request.form["category"]
        limit = float(request.form["limit_amount"])
        item = Budget.query.filter_by(
            user_id=current_user.id, category=category, month=month
        ).first()
        if item:
            item.limit_amount = limit
        else:
            db.session.add(Budget(
                user_id=current_user.id, category=category,
                month=month, limit_amount=limit
            ))
        db.session.commit()
        flash("Budget saved.", "success")
        return redirect(url_for("main.budgets", month=month))
    items = Budget.query.filter_by(user_id=current_user.id, month=month).all()
    spending = defaultdict(float)
    for expense in month_expenses(month):
        spending[expense.category] += expense.amount
    return render_template(
        "budgets.html", month=month, items=items, categories=CATEGORIES, spending=spending
    )

@main_bp.route("/budgets/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_budget(item_id):
    item = Budget.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    month = item.month
    db.session.delete(item)
    db.session.commit()
    return redirect(url_for("main.budgets", month=month))

@main_bp.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    if request.method == "POST":
        target_date = request.form.get("target_date") or None
        item = SavingsGoal(
            user_id=current_user.id,
            name=request.form["name"].strip(),
            target_amount=float(request.form["target_amount"]),
            current_amount=float(request.form.get("current_amount") or 0),
            target_date=datetime.strptime(target_date, "%Y-%m-%d").date() if target_date else None
        )
        db.session.add(item)
        db.session.commit()
        flash("Savings goal created.", "success")
        return redirect(url_for("main.goals"))
    items = SavingsGoal.query.filter_by(user_id=current_user.id).order_by(SavingsGoal.created_at.desc()).all()
    return render_template("goals.html", goals=items)

@main_bp.route("/goals/<int:item_id>/update", methods=["POST"])
@login_required
def update_goal(item_id):
    item = SavingsGoal.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    item.current_amount = max(0, float(request.form["current_amount"]))
    db.session.commit()
    flash("Goal progress updated.", "success")
    return redirect(url_for("main.goals"))

@main_bp.route("/goals/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_goal(item_id):
    item = SavingsGoal.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return redirect(url_for("main.goals"))

@main_bp.route("/reports")
@login_required
def reports():
    month = request.args.get("month", current_month())
    incomes = month_incomes(month)
    expenses = month_expenses(month)
    budgets = Budget.query.filter_by(user_id=current_user.id, month=month).all()
    goals = SavingsGoal.query.filter_by(user_id=current_user.id).all()
    analysis = analyze_finances(incomes, expenses, budgets, goals)
    return render_template("reports.html", month=month, analysis=analysis, budgets=budgets)

@main_bp.route("/insights")
@login_required
def insights():
    month = request.args.get("month", current_month())
    incomes = month_incomes(month)
    expenses = month_expenses(month)
    budgets = Budget.query.filter_by(user_id=current_user.id, month=month).all()
    goals = SavingsGoal.query.filter_by(user_id=current_user.id).all()
    analysis = analyze_finances(incomes, expenses, budgets, goals)
    ai_text = external_ai_summary(analysis)
    return render_template(
        "insights.html", month=month, analysis=analysis, ai_text=ai_text
    )

@main_bp.route("/api/monthly-summary")
@login_required
def monthly_summary():
    month = request.args.get("month", current_month())
    analysis = analyze_finances(
        month_incomes(month),
        month_expenses(month),
        Budget.query.filter_by(user_id=current_user.id, month=month).all(),
        SavingsGoal.query.filter_by(user_id=current_user.id).all()
    )
    return jsonify(analysis)
