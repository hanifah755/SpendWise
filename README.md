# SpendWise 💰

### A Personal Finance Tracking and Analytics Application

SpendWise is a personal finance management application designed to help users record transactions, monitor income and expenses, manage budgets, and understand their spending habits through financial analytics.

The project combines **Python, Flask, Pandas, NumPy, SQLite, HTML, CSS, and JavaScript** to create a practical financial tracking experience.

---

## ✨ Features

### 1. User Authentication
- Create a personal account.
- Secure password hashing.
- Login and logout functionality.
- Individual user accounts.

### 2. Dashboard
- View financial summaries.
- Monitor income and expenses.
- Check balances by currency.
- View recent transactions.

### 3. Transaction Management
- Add income and expenses.
- Select transaction categories.
- Support multiple currencies.
- Edit and delete transactions.
- Filter transactions by type and category.

### 4. Financial Analytics
- Calculate total income and expenses.
- Calculate net balance.
- Analyze spending by category.
- Identify the largest expense category.
- View financial summaries.

### 5. Budget Management
- Create monthly budgets.
- Set spending limits by category.
- Monitor spending against budgets.
- View remaining budget amounts.

### 6. Savings Goals
- Create personal savings goals.
- Set target amounts.
- Select target dates.
- Monitor savings progress.

### 7. Settings
- Update profile information.
- Change account password.
- Manage application preferences.
- Switch between light and dark themes.

### 8. Data Analysis
The project also includes a separate financial analysis script using Pandas and NumPy.

It performs:
- Data cleaning.
- Missing-value analysis.
- Duplicate detection.
- Transaction category analysis.
- Monthly spending analysis.
- Income and expense comparisons.
- Financial ratio calculations.
- Expense statistics.
- Savings insights.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| Pandas | Financial data analysis |
| NumPy | Numerical calculations |
| HTML5 | Page structure |
| CSS3 | Styling and responsive layouts |
| JavaScript | Interactive features |
| Flask-Login | User authentication |
| Werkzeug | Password hashing |

---

## 📁 Project Structure

```text
Spend Wise/
│
├── app.py
├── main.py
├── database.py
├── spendwise.db
├── requirements.txt
├── README.md
│
├── data/
│   └── transactions.csv
│
├── templates/
│   ├── base.html
│   ├── auth_base.html
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── transactions.html
│   ├── edit_transaction.html
│   ├── analytics.html
│   ├── budgets.html
│   ├── savings_goals.html
│   ├── settings.html
│   ├── help.html
│   └── error.html
│
└── static/
    ├── css/
    │   └── style.css
    │
    └── js/
        └── script.js
```

---

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Navigate into the project folder

```bash
cd "Spend Wise"
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

### 5. Open SpendWise

Visit the following address in your browser:

```text
http://127.0.0.1:5000
```

Create an account to start using the application.

---

## 📊 Data Analysis

The project includes a separate `main.py` script for analyzing financial transaction data.

To run the analysis:

```bash
python main.py
```

The script reads transaction data from:

```text
data/transactions.csv
```

It uses Pandas and NumPy to clean, process, and analyze financial records.

---

## 💱 Supported Currencies

- Ghanaian Cedi (GHS)
- US Dollar (USD)
- British Pound (GBP)
- Euro (EUR)
- Canadian Dollar (CAD)
- Nigerian Naira (NGN)

*SpendWise records transactions in their selected currencies. It does not currently perform automatic currency conversion.*

---

## 🔒 Security and Privacy

- Passwords are hashed before being stored.
- User transactions are associated with individual accounts.
- Database queries use parameterized SQL statements.

**Note:** This is a development project. Production deployment would require additional security measures, including secure secret-key management, HTTPS, and appropriate deployment configuration.

---

## 🚀 Future Improvements

Planned improvements include:

- Interactive financial analytics dashboards.
- Connecting the Pandas analysis directly to the application database.
- Savings goal contributions and progress tracking.
- More detailed budget notifications.
- Exporting financial reports.
- Improved visualizations.
- Automated financial insights.

---

## 🎯 Project Purpose

SpendWise was developed as a practical project to explore Python programming, data analysis, database management, and web application development.

It demonstrates how programming and data analysis can be combined to build a useful financial management tool.

---

## 👩‍💻 Author

**Hanifah Seidu Amadu**

Computer Science / Information Technology Student

Built with Python, curiosity, and a commitment to learning through practical projects.

---

⭐ If you find this project interesting, consider giving the repository a star!