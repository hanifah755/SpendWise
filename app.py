import json
from flask import session
from smarttrack import (
    process_csv,
    get_fingerprint,
    detect_recurring_transactions
)
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager, UserMixin, login_user,
    login_required, logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import create_tables, get_db_connection
from datetime import datetime
import sqlite3
import math


app = Flask(__name__)
import os

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "spendwise-development-secret"
)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

create_tables()


CURRENCIES = ["GHS", "USD", "GBP", "EUR", "CAD", "NGN"]

CATEGORIES = [
    "Salary", "Business", "Food", "Groceries", "Housing",
    "Transportation", "Healthcare", "Education",
    "Entertainment", "Shopping", "Utilities", "Other"
]


class User(UserMixin):

    def __init__(self, user_id, full_name, email, country, currency):
        self.id = user_id
        self.full_name = full_name
        self.email = email
        self.country = country
        self.currency = currency


@login_manager.user_loader
def load_user(user_id):

    connection = get_db_connection()

    user = connection.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    connection.close()

    if user:
        return User(
            user["id"],
            user["full_name"],
            user["email"],
            user["country"],
            user["currency"]
        )

    return None

# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/")
@login_required
def home():

    connection = get_db_connection()

    # Financial totals grouped by currency
    income_rows = connection.execute("""
        SELECT currency, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
        AND transaction_type = 'income'
        GROUP BY currency
    """, (current_user.id,)).fetchall()

    expense_rows = connection.execute("""
        SELECT currency, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
        AND transaction_type = 'expense'
        GROUP BY currency
    """, (current_user.id,)).fetchall()

    # Recent transactions
    recent_transactions = connection.execute("""
        SELECT *
        FROM transactions
        WHERE user_id = ?
        ORDER BY transaction_date DESC, id DESC
        LIMIT 5
    """, (current_user.id,)).fetchall()

    # Savings goals
    savings_goal_count = connection.execute("""
        SELECT COUNT(*) AS total
        FROM savings_goals
        WHERE user_id = ?
    """, (current_user.id,)).fetchone()["total"]

    # Current month totals in preferred currency
    current_month = datetime.now().strftime("%Y-%m")

    monthly_income = connection.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ?
        AND currency = ?
        AND transaction_type = 'income'
        AND substr(transaction_date, 1, 7) = ?
    """, (
        current_user.id,
        current_user.currency,
        current_month
    )).fetchone()["total"]

    monthly_expenses = connection.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ?
        AND currency = ?
        AND transaction_type = 'expense'
        AND substr(transaction_date, 1, 7) = ?
    """, (
        current_user.id,
        current_user.currency,
        current_month
    )).fetchone()["total"]

    # Top spending category this month
    top_category = connection.execute("""
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
        AND currency = ?
        AND transaction_type = 'expense'
        AND substr(transaction_date, 1, 7) = ?
        GROUP BY category
        ORDER BY total DESC
        LIMIT 1
    """, (
        current_user.id,
        current_user.currency,
        current_month
    )).fetchone()

    connection.close()

    income_by_currency = {
        row["currency"]: row["total"] or 0
        for row in income_rows
    }

    expenses_by_currency = {
        row["currency"]: row["total"] or 0
        for row in expense_rows
    }

    all_currencies = (
        set(income_by_currency) |
        set(expenses_by_currency)
    )

    balance_by_currency = {
        currency:
        income_by_currency.get(currency, 0)
        - expenses_by_currency.get(currency, 0)
        for currency in all_currencies
    }

    # Dashboard insights
    insights = []

    if monthly_income == 0 and monthly_expenses == 0:
        insights.append(
            "You haven't recorded any transactions this month yet."
        )

    else:
        if monthly_income > monthly_expenses:
            insights.append(
                "Your recorded income is higher than your expenses this month."
            )

        elif monthly_expenses > monthly_income:
            insights.append(
                "Your recorded expenses are higher than your income this month."
            )

        else:
            insights.append(
                "Your recorded income and expenses are currently equal this month."
            )

    if top_category:
        insights.append(
            f"{top_category['category']} is your highest spending category "
            f"this month ({current_user.currency} "
            f"{top_category['total']:,.2f})."
        )

    return render_template(
        "index.html",
        income_by_currency=income_by_currency,
        expenses_by_currency=expenses_by_currency,
        balance_by_currency=balance_by_currency,
        recent_transactions=recent_transactions,
        savings_goal_count=savings_goal_count,
        monthly_income=monthly_income,
        monthly_expenses=monthly_expenses,
        monthly_balance=monthly_income - monthly_expenses,
        insights=insights,
        currency=current_user.currency
    )


# --------------------------------------------------
# SIGNUP
# --------------------------------------------------

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        country = request.form.get("country", "").strip()
        currency = request.form.get("currency", "")

        if not all([full_name, email, password, country]):
            flash("Please complete all required fields.")
            return redirect(url_for("signup"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("signup"))

        if currency not in CURRENCIES:
            flash("Please select a valid currency.")
            return redirect(url_for("signup"))

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()

        try:
            connection.execute("""
                INSERT INTO users
                (full_name, email, password, country, currency)
                VALUES (?, ?, ?, ?, ?)
            """, (
                full_name,
                email,
                hashed_password,
                country,
                currency
            ))

            connection.commit()

        except sqlite3.IntegrityError:
            flash("This email is already registered.")
            return redirect(url_for("signup"))

        finally:
            connection.close()

        flash("Account created successfully! Please log in.")
        return redirect(url_for("login"))

    return render_template("signup.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password"], password):

            account = User(
                user["id"],
                user["full_name"],
                user["email"],
                user["country"],
                user["currency"]
            )

            login_user(account)

            return redirect(url_for("home"))

        flash("Incorrect email or password. Please try again.")

    return render_template("login.html")


# --------------------------------------------------
# TRANSACTION VALIDATION
# --------------------------------------------------

def validate_transaction(form):

    try:
        amount = float(form.get("amount"))

        if not math.isfinite(amount) or amount <= 0:
            return None

    except (ValueError, TypeError):
        return None

    transaction_type = form.get("transaction_type")
    currency = form.get("currency")
    category = form.get("category")
    description = form.get("description", "").strip()
    transaction_date = form.get("transaction_date")

    if transaction_type not in ["income", "expense"]:
        return None

    if currency not in CURRENCIES:
        return None

    if category not in CATEGORIES:
        return None

    try:
        datetime.strptime(transaction_date, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None

    return (
        amount,
        currency,
        category,
        transaction_type,
        description,
        transaction_date
    )


# --------------------------------------------------
# TRANSACTIONS
# --------------------------------------------------

@app.route("/transactions", methods=["GET", "POST"])
@login_required
def transactions():

    connection = get_db_connection()

    if request.method == "POST":

        details = validate_transaction(request.form)

        if details is None:
            connection.close()
            flash("Please check your transaction details.")
            return redirect(url_for("transactions"))

        connection.execute("""
            INSERT INTO transactions
            (user_id, amount, currency, category, transaction_type,
             description, transaction_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (current_user.id, *details))

        connection.commit()
        connection.close()

        flash("Transaction saved successfully!")
        return redirect(url_for("transactions"))

    transaction_type = request.args.get("type", "")
    category = request.args.get("category", "")

    query = """
        SELECT * FROM transactions
        WHERE user_id = ?
    """

    parameters = [current_user.id]

    if transaction_type in ["income", "expense"]:
        query += " AND transaction_type = ?"
        parameters.append(transaction_type)

    if category in CATEGORIES:
        query += " AND category = ?"
        parameters.append(category)

    query += " ORDER BY transaction_date DESC, id DESC"

    saved_transactions = connection.execute(
        query, parameters
    ).fetchall()

    connection.close()

    return render_template(
        "transactions.html",
        transactions=saved_transactions,
        categories=CATEGORIES,
        selected_type=transaction_type,
        selected_category=category
    )


# --------------------------------------------------
# EDIT TRANSACTION
# --------------------------------------------------

@app.route("/transactions/edit/<int:transaction_id>", methods=["GET", "POST"])
@login_required
def edit_transaction(transaction_id):

    connection = get_db_connection()

    transaction = connection.execute("""
        SELECT * FROM transactions
        WHERE id = ? AND user_id = ?
    """, (transaction_id, current_user.id)).fetchone()

    if transaction is None:
        connection.close()
        flash("Transaction not found.")
        return redirect(url_for("transactions"))

    if request.method == "POST":

        details = validate_transaction(request.form)

        if details is None:
            connection.close()
            flash("Please check your transaction details.")
            return redirect(url_for(
                "edit_transaction",
                transaction_id=transaction_id
            ))

        connection.execute("""
            UPDATE transactions
            SET amount = ?, currency = ?, category = ?,
                transaction_type = ?, description = ?,
                transaction_date = ?
            WHERE id = ? AND user_id = ?
        """, (*details, transaction_id, current_user.id))

        connection.commit()
        connection.close()

        flash("Transaction updated successfully!")
        return redirect(url_for("transactions"))

    connection.close()

    return render_template(
        "edit_transaction.html",
        transaction=transaction,
        categories=CATEGORIES,
        currencies=CURRENCIES
    )


# --------------------------------------------------
# DELETE TRANSACTION
# --------------------------------------------------

@app.route("/transactions/delete/<int:transaction_id>", methods=["POST"])
@login_required
def delete_transaction(transaction_id):

    connection = get_db_connection()

    connection.execute("""
        DELETE FROM transactions
        WHERE id = ? AND user_id = ?
    """, (transaction_id, current_user.id))

    connection.commit()
    connection.close()

    flash("Transaction deleted successfully.")

    return redirect(url_for("transactions"))


# --------------------------------------------------
# ANALYTICS
# --------------------------------------------------

@app.route("/analytics")
@login_required
def analytics():

    currency = current_user.currency

    connection = get_db_connection()

    income = connection.execute("""
        SELECT SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
        AND transaction_type = 'income'
        AND currency = ?
    """, (current_user.id, currency)).fetchone()

    expenses = connection.execute("""
        SELECT SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
        AND transaction_type = 'expense'
        AND currency = ?
    """, (current_user.id, currency)).fetchone()

    category_rows = connection.execute("""
        SELECT category, SUM(amount) AS total
        FROM transactions
        WHERE user_id = ?
        AND transaction_type = 'expense'
        AND currency = ?
        GROUP BY category
        ORDER BY total DESC
    """, (current_user.id, currency)).fetchall()

    connection.close()

    total_income = income["total"] or 0
    total_expenses = expenses["total"] or 0

    category_totals = {
        row["category"]: row["total"]
        for row in category_rows
    }

    net_balance = total_income - total_expenses

    return render_template(
        "analytics.html",
        total_income=total_income,
        total_expenses=total_expenses,
        net_balance=net_balance,
        category_totals=category_totals,
        currency=currency
    )


# --------------------------------------------------
# BUDGETS
# --------------------------------------------------

@app.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():

    current_month = datetime.now().strftime("%Y-%m")

    if request.method == "POST":

        category = request.form.get("category")
        currency = request.form.get("currency")
        month = request.form.get("month", current_month)

        try:
            amount = float(request.form.get("amount"))

            if not math.isfinite(amount) or amount <= 0:
                raise ValueError

            datetime.strptime(month, "%Y-%m")

        except (ValueError, TypeError):
            flash("Please enter a valid budget amount and month.")
            return redirect(url_for("budgets"))

        if category not in CATEGORIES or currency not in CURRENCIES:
            flash("Please select a valid category and currency.")
            return redirect(url_for("budgets"))

        connection = get_db_connection()

        connection.execute("""
            INSERT INTO budgets
            (user_id, category, amount, currency, month)
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(user_id, category, currency, month)
            DO UPDATE SET amount = excluded.amount
        """, (
            current_user.id,
            category,
            amount,
            currency,
            month
        ))

        connection.commit()
        connection.close()

        flash("Budget saved successfully!")
        return redirect(url_for("budgets", month=month))

    selected_month = request.args.get("month", current_month)

    try:
        datetime.strptime(selected_month, "%Y-%m")
    except ValueError:
        selected_month = current_month

    connection = get_db_connection()

    budget_rows = connection.execute("""
        SELECT * FROM budgets
        WHERE user_id = ? AND month = ?
        ORDER BY category
    """, (current_user.id, selected_month)).fetchall()

    budget_list = []

    for budget in budget_rows:

        spent = connection.execute("""
            SELECT SUM(amount) AS total
            FROM transactions
            WHERE user_id = ?
            AND category = ?
            AND currency = ?
            AND transaction_type = 'expense'
            AND substr(transaction_date, 1, 7) = ?
        """, (
            current_user.id,
            budget["category"],
            budget["currency"],
            selected_month
        )).fetchone()

        budget_data = dict(budget)
        budget_data["spent"] = spent["total"] or 0

        budget_list.append(budget_data)

    connection.close()

    preferred_budgets = [
        budget for budget in budget_list
        if budget["currency"] == current_user.currency
    ]

    total_budget = sum(
        budget["amount"] for budget in preferred_budgets
    )

    total_spent = sum(
        budget["spent"] for budget in preferred_budgets
    )

    remaining_budget = total_budget - total_spent

    return render_template(
        "budgets.html",
        budgets=budget_list,
        total_budget=total_budget,
        total_spent=total_spent,
        remaining_budget=remaining_budget,
        currency=current_user.currency,
        selected_month=selected_month,
        categories=CATEGORIES,
        currencies=CURRENCIES
    )


# --------------------------------------------------
# SAVINGS GOALS
# --------------------------------------------------

@app.route("/savings-goals", methods=["GET", "POST"])
@login_required
def savings_goals():

    if request.method == "POST":

        goal_name = request.form.get("goal_name", "").strip()
        currency = request.form.get("currency")
        target_date = request.form.get("target_date") or None

        try:
            target_amount = float(request.form.get("target_amount"))

            if not math.isfinite(target_amount) or target_amount <= 0:
                raise ValueError

        except (ValueError, TypeError):
            flash("Please enter a valid savings target.")
            return redirect(url_for("savings_goals"))

        if not goal_name:
            flash("Please enter a name for your savings goal.")
            return redirect(url_for("savings_goals"))

        if currency not in CURRENCIES:
            flash("Please select a valid currency.")
            return redirect(url_for("savings_goals"))

        if target_date:
            try:
                datetime.strptime(target_date, "%Y-%m-%d")
            except ValueError:
                flash("Please enter a valid target date.")
                return redirect(url_for("savings_goals"))

        connection = get_db_connection()

        connection.execute("""
            INSERT INTO savings_goals
            (user_id, goal_name, target_amount, current_amount,
             currency, target_date)
            VALUES (?, ?, ?, 0, ?, ?)
        """, (
            current_user.id,
            goal_name,
            target_amount,
            currency,
            target_date
        ))

        connection.commit()
        connection.close()

        flash("Savings goal created successfully!")
        return redirect(url_for("savings_goals"))

    connection = get_db_connection()

    goals = connection.execute("""
        SELECT * FROM savings_goals
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (current_user.id,)).fetchall()

    connection.close()

    preferred_goals = [
        goal for goal in goals
        if goal["currency"] == current_user.currency
    ]

    total_saved = sum(
        goal["current_amount"] or 0
        for goal in preferred_goals
    )

    total_target = sum(
        goal["target_amount"]
        for goal in preferred_goals
    )

    return render_template(
        "savings_goals.html",
        goals=goals,
        total_saved=total_saved,
        total_target=total_target,
        active_goals=len(goals),
        currencies=CURRENCIES,
        currency=current_user.currency
    )


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():

    connection = get_db_connection()

    if request.method == "POST":

        form_type = request.form.get("form_type")

        # UPDATE PROFILE
        if form_type == "profile":

            full_name = request.form.get("full_name", "").strip()

            if not full_name:
                connection.close()
                flash("Your name cannot be empty.")
                return redirect(url_for("settings"))

            connection.execute("""
                UPDATE users
                SET full_name = ?
                WHERE id = ?
            """, (full_name, current_user.id))

            connection.commit()

            current_user.full_name = full_name

            connection.close()

            flash("Profile updated successfully!")
            return redirect(url_for("settings"))

        # CHANGE PASSWORD
        elif form_type == "password":

            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            user = connection.execute("""
                SELECT password FROM users
                WHERE id = ?
            """, (current_user.id,)).fetchone()

            if not check_password_hash(user["password"], current_password):
                connection.close()
                flash("Your current password is incorrect.")
                return redirect(url_for("settings"))

            if len(new_password) < 8:
                connection.close()
                flash("Your new password must contain at least 8 characters.")
                return redirect(url_for("settings"))

            if new_password != confirm_password:
                connection.close()
                flash("Your new passwords do not match.")
                return redirect(url_for("settings"))

            hashed_password = generate_password_hash(new_password)

            connection.execute("""
                UPDATE users
                SET password = ?
                WHERE id = ?
            """, (hashed_password, current_user.id))

            connection.commit()
            connection.close()

            flash("Password changed successfully!")
            return redirect(url_for("settings"))

        connection.close()

    # Ensure settings record exists
    connection.execute("""
        INSERT OR IGNORE INTO user_settings (user_id)
        VALUES (?)
    """, (current_user.id,))

    connection.commit()

    user_settings = connection.execute("""
        SELECT * FROM user_settings
        WHERE user_id = ?
    """, (current_user.id,)).fetchone()

    connection.close()

    return render_template(
        "settings.html",
        user_settings=user_settings
    )

# --------------------------------------------------
# SMARTTRACK
# --------------------------------------------------

@app.route("/smarttrack", methods=["GET"])
@login_required
def smarttrack():

    connection = get_db_connection()

    # Get this user's transactions
    transaction_rows = connection.execute("""
        SELECT
            amount,
            currency,
            category,
            transaction_type,
            description,
            transaction_date
        FROM transactions
        WHERE user_id = ?
        ORDER BY transaction_date ASC
    """, (current_user.id,)).fetchall()

    # Convert SQLite rows into dictionaries
    transaction_list = [
        dict(transaction)
        for transaction in transaction_rows
    ]

    # Detect recurring transactions
    recurring_transactions = detect_recurring_transactions(
        transaction_list
    )

    # Get CSV import history
    import_history = connection.execute("""
        SELECT *
        FROM import_batches
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 10
    """, (current_user.id,)).fetchall()

    connection.close()

    return render_template(
        "smarttrack.html",
        import_history=import_history,
        recurring_transactions=recurring_transactions
    )

# --------------------------------------------------
# SMARTTRACK CSV PREVIEW
# --------------------------------------------------

@app.route("/smarttrack/preview", methods=["POST"])
@login_required
def smarttrack_preview():

    uploaded_file = request.files.get("file")

    if not uploaded_file or not uploaded_file.filename:
        flash("Please select a CSV file.")
        return redirect(url_for("smarttrack"))

    if not uploaded_file.filename.lower().endswith(".csv"):
        flash("Only CSV files are supported.")
        return redirect(url_for("smarttrack"))

    try:

        file_content = uploaded_file.read()

        if not file_content:
            raise ValueError("The selected file is empty.")

        transactions, errors = process_csv(
            file_content,
            current_user.currency
        )

        if not transactions:
            raise ValueError(
                "No valid transactions were found."
            )

        connection = get_db_connection()

        preview_transactions = []

        duplicate_count = 0

        for transaction in transactions:

            fingerprint = get_fingerprint(transaction)

            existing = connection.execute("""
                SELECT id
                FROM imported_transactions
                WHERE user_id = ? AND fingerprint = ?
            """, (
                current_user.id,
                fingerprint
            )).fetchone()

            # Also check existing manual transactions.
            if not existing:

                existing = connection.execute("""
                    SELECT id
                    FROM transactions
                    WHERE user_id = ?
                    AND amount = ?
                    AND currency = ?
                    AND category = ?
                    AND transaction_type = ?
                    AND LOWER(TRIM(COALESCE(description, ''))) = ?
                    AND transaction_date = ?
                    LIMIT 1
                """, (
                    current_user.id,
                    transaction["amount"],
                    transaction["currency"],
                    transaction["category"],
                    transaction["transaction_type"],
                    transaction["description"].strip().lower(),
                    transaction["transaction_date"]
                )).fetchone()

            transaction["fingerprint"] = fingerprint
            transaction["duplicate"] = bool(existing)

            if existing:
                duplicate_count += 1

            preview_transactions.append(transaction)

        connection.close()

        return render_template(
            "smarttrack.html",
            import_history=[],
            preview_transactions=preview_transactions,
            import_errors=errors,
            duplicate_count=duplicate_count,
            filename=uploaded_file.filename
        )

    except ValueError as error:

        flash(str(error))
        return redirect(url_for("smarttrack"))


# --------------------------------------------------
# SMARTTRACK IMPORT
# --------------------------------------------------

@app.route("/smarttrack/import", methods=["POST"])
@login_required
def smarttrack_import():

    try:

        transactions = json.loads(
            request.form.get("preview_data", "[]")
        )

        filename = request.form.get(
            "filename",
            "uploaded_statement.csv"
        )

        if not isinstance(transactions, list) or not transactions:
            raise ValueError("No transactions were submitted.")

        if len(transactions) > 10000:
            raise ValueError("Too many transactions in one import.")

        connection = get_db_connection()

        connection.execute("""
            INSERT INTO import_batches
            (user_id, filename, total_rows)
            VALUES (?, ?, ?)
        """, (
            current_user.id,
            filename[:255],
            len(transactions)
        ))

        batch_id = connection.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]

        imported_count = 0
        duplicate_count = 0
        failed_count = 0

        for transaction in transactions:

            try:

                amount = float(transaction["amount"])

                currency = transaction["currency"]
                category = transaction["category"]
                transaction_type = transaction["transaction_type"]
                description = str(transaction["description"]).strip()
                transaction_date = transaction["transaction_date"]

                if not math.isfinite(amount) or amount <= 0:
                    raise ValueError

                if currency not in CURRENCIES:
                    raise ValueError

                if category not in CATEGORIES:
                    raise ValueError

                if transaction_type not in ["income", "expense"]:
                    raise ValueError

                datetime.strptime(
                    transaction_date,
                    "%Y-%m-%d"
                )

                clean_transaction = {
                    "amount": amount,
                    "currency": currency,
                    "category": category,
                    "transaction_type": transaction_type,
                    "description": description,
                    "transaction_date": transaction_date
                }

                fingerprint = get_fingerprint(
                    clean_transaction
                )

                # Check previously imported transactions.
                duplicate = connection.execute("""
                    SELECT id
                    FROM imported_transactions
                    WHERE user_id = ? AND fingerprint = ?
                """, (
                    current_user.id,
                    fingerprint
                )).fetchone()

                # Check manual transactions too.
                if not duplicate:

                    duplicate = connection.execute("""
                        SELECT id
                        FROM transactions
                        WHERE user_id = ?
                        AND amount = ?
                        AND currency = ?
                        AND category = ?
                        AND transaction_type = ?
                        AND LOWER(TRIM(COALESCE(description, ''))) = ?
                        AND transaction_date = ?
                        LIMIT 1
                    """, (
                        current_user.id,
                        amount,
                        currency,
                        category,
                        transaction_type,
                        description.lower(),
                        transaction_date
                    )).fetchone()

                if duplicate:
                    duplicate_count += 1
                    continue

                cursor = connection.execute("""
                    INSERT INTO transactions
                    (
                        user_id,
                        amount,
                        currency,
                        category,
                        transaction_type,
                        description,
                        transaction_date
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    current_user.id,
                    amount,
                    currency,
                    category,
                    transaction_type,
                    description,
                    transaction_date
                ))

                transaction_id = cursor.lastrowid

                connection.execute("""
                    INSERT INTO imported_transactions
                    (
                        user_id,
                        transaction_id,
                        batch_id,
                        fingerprint
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    current_user.id,
                    transaction_id,
                    batch_id,
                    fingerprint
                ))

                imported_count += 1

            except (ValueError, KeyError, TypeError):
                failed_count += 1

        connection.execute("""
            UPDATE import_batches
            SET imported_count = ?,
                duplicate_count = ?,
                failed_count = ?
            WHERE id = ? AND user_id = ?
        """, (
            imported_count,
            duplicate_count,
            failed_count,
            batch_id,
            current_user.id
        ))

        connection.commit()
        connection.close()

        flash(
            f"Import complete! {imported_count} imported, "
            f"{duplicate_count} duplicates skipped, "
            f"{failed_count} invalid rows."
        )

        return redirect(url_for("smarttrack"))

    except (ValueError, TypeError, json.JSONDecodeError):

        flash("The import could not be processed.")
        return redirect(url_for("smarttrack"))
# --------------------------------------------------
# HELP
# --------------------------------------------------

@app.route("/help")
@login_required
def help():

    return render_template("help.html")

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have logged out successfully.")

    return redirect(url_for("login"))




if __name__ == "__main__":
    app.run(debug=True)