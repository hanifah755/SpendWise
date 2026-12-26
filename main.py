import pandas as pd
import numpy as np


# ==========================================
# 1. LOAD DATA
# ==========================================

df = pd.read_csv("data/transactions.csv")

print("\n===== DATA PREVIEW =====")
print(df.head())

print("\n===== DATA INFORMATION =====")
df.info()

print("\n===== MISSING VALUES =====")
print(df.isnull().sum())

print("\n===== DUPLICATE RECORDS =====")
print(df.duplicated().sum())
print(df[df.duplicated()])

print("\n===== NEGATIVE TRANSACTIONS =====")
print(df[df["amount"] < 0])

print("\n===== TRANSACTION CATEGORIES =====")
print(df["category"].value_counts())

print("\n===== MISSING PAYMENT METHODS =====")
print(df["payment_method"].isnull().sum())


# ==========================================
# 2. CLEAN DATA
# ==========================================

print("\n===== CLEANING DATA =====")

df = df.drop_duplicates()
df = df.dropna(subset=["amount"])
df = df[df["amount"] >= 0]
df = df[df["category"] != "Unknown"]

df["date"] = pd.to_datetime(df["date"], errors="coerce")
df = df.dropna(subset=["date"])

df = df.reset_index(drop=True)

print("Data cleaning completed successfully.")

print("\n===== CLEANED DATA INFORMATION =====")
df.info()

print("\n===== REMAINING MISSING VALUES =====")
print(df.isnull().sum())


# ==========================================
# 3. FINANCIAL SUMMARY
# ==========================================

total_income = df[df["type"] == "Income"]["amount"].sum()

total_expenses = df[df["type"] == "Expense"]["amount"].sum()

net_balance = total_income - total_expenses

print("\n===== SPENDWISE FINANCIAL SUMMARY =====")

print(f"Total Income: ${total_income:.2f}")
print(f"Total Expenses: ${total_expenses:.2f}")
print(f"Net Balance: ${net_balance:.2f}")


# ==========================================
# 4. SPENDING BY CATEGORY
# ==========================================

expenses = df[df["type"] == "Expense"].copy()

category_spending = expenses.groupby("category")["amount"].sum()

print("\n===== SPENDING BY CATEGORY =====")
print(category_spending)

if not category_spending.empty:

    biggest_category = category_spending.idxmax()
    biggest_amount = category_spending.max()

    print("\n===== BIGGEST SPENDING CATEGORY =====")
    print(f"Category: {biggest_category}")
    print(f"Amount: ${biggest_amount:.2f}")

else:
    biggest_category = None
    biggest_amount = 0

    print("\nNo expense categories available.")


# ==========================================
# 5. MONTHLY SPENDING
# ==========================================

expenses["month"] = expenses["date"].dt.to_period("M")

monthly_spending = expenses.groupby("month")["amount"].sum()

print("\n===== MONTHLY SPENDING =====")
print(monthly_spending)

if not monthly_spending.empty:

    highest_month = monthly_spending.idxmax()
    highest_amount = monthly_spending.max()

    print("\n===== HIGHEST SPENDING MONTH =====")
    print(f"Month: {highest_month}")
    print(f"Amount: ${highest_amount:.2f}")

else:
    print("\nNo monthly spending data available.")


# ==========================================
# 6. MONTHLY INCOME VS EXPENSES
# ==========================================

df["month"] = df["date"].dt.to_period("M")

monthly_finances = df.groupby(
    ["month", "type"]
)["amount"].sum().unstack(fill_value=0)

# Ensure both columns exist
for transaction_type in ["Income", "Expense"]:

    if transaction_type not in monthly_finances.columns:
        monthly_finances[transaction_type] = 0

monthly_finances = monthly_finances[
    ["Income", "Expense"]
]

print("\n===== MONTHLY INCOME VS EXPENSES =====")
print(monthly_finances)


# ==========================================
# 7. MONTHLY SAVINGS
# ==========================================

monthly_finances["Savings"] = (
    monthly_finances["Income"]
    - monthly_finances["Expense"]
)

print("\n===== MONTHLY SAVINGS =====")
print(monthly_finances["Savings"])

if not monthly_finances.empty:

    best_savings_month = monthly_finances["Savings"].idxmax()
    best_savings_amount = monthly_finances["Savings"].max()

    lowest_savings_month = monthly_finances["Savings"].idxmin()
    lowest_savings_amount = monthly_finances["Savings"].min()

    print("\n===== SAVINGS INSIGHTS =====")

    print(f"Best savings month: {best_savings_month}")
    print(f"Amount saved: ${best_savings_amount:.2f}")

    print(f"Lowest savings month: {lowest_savings_month}")
    print(f"Amount saved: ${lowest_savings_amount:.2f}")


# ==========================================
# 8. TOP 5 LARGEST EXPENSES
# ==========================================

top_expenses = expenses.nlargest(5, "amount")

print("\n===== TOP 5 LARGEST EXPENSES =====")

print(
    top_expenses[
        ["date", "description", "category", "amount"]
    ]
)


# ==========================================
# 9. FINANCIAL RATIOS
# ==========================================

if total_income > 0:

    expense_ratio = (
        total_expenses / total_income
    ) * 100

    savings_ratio = (
        net_balance / total_income
    ) * 100

else:

    expense_ratio = 0
    savings_ratio = 0


print("\n===== FINANCIAL RATIOS =====")

print(f"Expense Ratio: {expense_ratio:.2f}%")
print(f"Savings Ratio: {savings_ratio:.2f}%")


# ==========================================
# 10. EXPENSE STATISTICS
# ==========================================

expense_amounts = expenses["amount"].to_numpy()

print("\n===== EXPENSE STATISTICS =====")

if len(expense_amounts) > 0:

    average_expense = np.mean(expense_amounts)
    median_expense = np.median(expense_amounts)
    maximum_expense = np.max(expense_amounts)
    minimum_expense = np.min(expense_amounts)

    print(f"Average Expense: ${average_expense:.2f}")
    print(f"Median Expense: ${median_expense:.2f}")
    print(f"Maximum Expense: ${maximum_expense:.2f}")
    print(f"Minimum Expense: ${minimum_expense:.2f}")

    print("Total:", np.sum(expense_amounts))
    print("Standard Deviation:", np.std(expense_amounts))

    print("\nSorted Expense Amounts:")
    print(np.sort(expense_amounts))

else:

    print("No expense records available.")


# ==========================================
# 11. CATEGORY SPENDING PERCENTAGES
# ==========================================

if total_expenses > 0:

    category_percentages = (
        category_spending / total_expenses
    ) * 100

else:

    category_percentages = category_spending * 0


print("\n===== CATEGORY SPENDING PERCENTAGES =====")
print(category_percentages.round(2))


# ==========================================
# 12. FINANCIAL HEALTH ASSESSMENT
# ==========================================

print("\n===== FINANCIAL HEALTH ASSESSMENT =====")

if savings_ratio >= 30:

    print("Savings Status: Excellent")

elif savings_ratio >= 20:

    print("Savings Status: Good")

elif savings_ratio >= 10:

    print("Savings Status: Fair")

else:

    print("Savings Status: Needs Improvement")


if biggest_category is not None:

    print(f"Your largest expense category is {biggest_category}.")

    if total_expenses > 0:

        print(
            f"{biggest_category} accounts for "
            f"{category_percentages.max():.2f}% of your expenses."
        )


if not monthly_finances.empty:

    if monthly_finances["Savings"].min() > 0:

        print("You maintained positive savings in every month.")

    else:

        print("You had at least one month with zero or negative savings.")


print("\n===== ANALYSIS COMPLETED =====")