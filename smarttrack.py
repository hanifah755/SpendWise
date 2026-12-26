import csv
import hashlib
import io
import re
from datetime import datetime, timedelta
from collections import defaultdict


# --------------------------------------------------
# AUTOMATIC CATEGORISATION
# --------------------------------------------------

CATEGORY_KEYWORDS = {
    "Food": [
        "restaurant", "food", "lunch", "dinner",
        "breakfast", "pizza", "burger", "cafe"
    ],
    "Groceries": [
        "supermarket", "market", "grocery",
        "provisions", "shoprite", "melcom"
    ],
    "Transportation": [
        "uber", "bolt", "taxi", "transport",
        "fuel", "petrol", "diesel", "trotro"
    ],
    "Housing": [
        "rent", "landlord", "accommodation"
    ],
    "Healthcare": [
        "hospital", "clinic", "pharmacy",
        "medicine", "medical"
    ],
    "Education": [
        "school", "university", "tuition",
        "books", "course"
    ],
    "Entertainment": [
        "netflix", "spotify", "movie",
        "cinema", "game", "subscription"
    ],
    "Shopping": [
        "clothing", "fashion", "shoes",
        "clothes", "mall", "shopping"
    ],
    "Utilities": [
        "electricity", "water", "internet",
        "wifi", "airtime", "data", "ecg"
    ],
    "Salary": [
        "salary", "payroll", "wages"
    ],
    "Business": [
        "business", "sales", "client payment"
    ]
}


def clean_description(description):
    if not description:
        return ""

    return re.sub(
        r"\s+",
        " ",
        str(description).lower().strip()
    )


def categorise_transaction(description):
    description = clean_description(description)

    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            pattern = r"\b" + re.escape(keyword) + r"\b"

            if re.search(pattern, description):
                return category

    return "Other"


# --------------------------------------------------
# TRANSACTION FINGERPRINT
# --------------------------------------------------

def create_transaction_fingerprint(
    amount,
    currency,
    category,
    transaction_type,
    description,
    transaction_date
):
    details = "|".join([
        f"{float(amount):.2f}",
        str(currency).upper().strip(),
        str(category).lower().strip(),
        str(transaction_type).lower().strip(),
        clean_description(description),
        str(transaction_date).strip()
    ])

    return hashlib.sha256(
        details.encode("utf-8")
    ).hexdigest()


# --------------------------------------------------
# CSV DATE CONVERSION
# --------------------------------------------------

def normalise_date(value):
    value = str(value).strip()

    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d"
    ]

    for date_format in formats:
        try:
            return datetime.strptime(
                value,
                date_format
            ).strftime("%Y-%m-%d")

        except ValueError:
            continue

    raise ValueError("Invalid transaction date")


# --------------------------------------------------
# CSV COLUMN DETECTION
# --------------------------------------------------

COLUMN_ALIASES = {
    "date": [
        "date", "transaction date", "trans date"
    ],
    "description": [
        "description", "details", "narration",
        "transaction description", "reference"
    ],
    "amount": [
        "amount", "transaction amount", "value"
    ],
    "currency": [
        "currency", "ccy"
    ],
    "type": [
        "type", "transaction type"
    ],
    "category": [
        "category"
    ]
}


def find_column(headers, field):
    aliases = COLUMN_ALIASES[field]

    for header in headers:
        normalised = header.strip().lower()

        if normalised in aliases:
            return header

    return None


# --------------------------------------------------
# CSV PROCESSING
# --------------------------------------------------

def process_csv(file_content, default_currency):

    try:
        text = file_content.decode("utf-8-sig")

    except UnicodeDecodeError:
        text = file_content.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))

    if not reader.fieldnames:
        raise ValueError("The CSV file is empty.")

    columns = {
        field: find_column(reader.fieldnames, field)
        for field in COLUMN_ALIASES
    }

    required = ["date", "description", "amount"]

    missing = [
        field for field in required
        if not columns[field]
    ]

    if missing:
        raise ValueError(
            "Missing required CSV columns: "
            + ", ".join(missing)
        )

    transactions = []
    errors = []

    for row_number, row in enumerate(reader, start=2):

        try:
            date = normalise_date(
                row[columns["date"]]
            )

            description = str(
                row[columns["description"]] or ""
            ).strip()

            raw_amount = str(
                row[columns["amount"]] or ""
            ).strip()

            raw_amount = raw_amount.replace(",", "")

            raw_amount = re.sub(
                r"[^\d.\-]",
                "",
                raw_amount
            )

            amount = float(raw_amount)

            if amount == 0:
                raise ValueError("Amount cannot be zero.")

            if not description:
                raise ValueError("Description is missing.")

            transaction_type = None

            if columns["type"]:

                raw_type = str(
                    row[columns["type"]] or ""
                ).strip().lower()

                if raw_type in ["income", "credit", "deposit"]:
                    transaction_type = "income"

                elif raw_type in ["expense", "debit", "withdrawal"]:
                    transaction_type = "expense"

            if transaction_type is None:
                transaction_type = (
                    "expense" if amount < 0 else "income"
                )

            amount = abs(amount)

            currency = default_currency

            if columns["currency"]:

                supplied_currency = str(
                    row[columns["currency"]] or ""
                ).strip().upper()

                if supplied_currency:
                    currency = supplied_currency

            category = categorise_transaction(
                description
            )

            transactions.append({
                "amount": amount,
                "currency": currency,
                "category": category,
                "transaction_type": transaction_type,
                "description": description,
                "transaction_date": date
            })

        except (ValueError, TypeError):
            errors.append(
                f"Row {row_number}: Invalid transaction data."
            )

    return transactions, errors


# --------------------------------------------------
# DUPLICATE DETECTION
# --------------------------------------------------

def get_fingerprint(transaction):

    return create_transaction_fingerprint(
        transaction["amount"],
        transaction["currency"],
        transaction["category"],
        transaction["transaction_type"],
        transaction["description"],
        transaction["transaction_date"]
    )


# --------------------------------------------------
# RECURRING TRANSACTION DETECTION
# --------------------------------------------------

def detect_recurring_transactions(transactions):
    """
    Detect repeated transactions using:
    - Similar descriptions
    - Same currency
    - Same transaction type
    - Similar amounts
    - Repeated dates

    Returns a list of suspected recurring transactions.
    """

    grouped = defaultdict(list)

    # Group similar transactions.
    for transaction in transactions:

        description = clean_description(
            transaction["description"]
        )

        key = (
            description,
            transaction["currency"],
            transaction["transaction_type"]
        )

        grouped[key].append(transaction)

    recurring = []

    for key, records in grouped.items():

        if len(records) < 3:
            continue

        records.sort(
            key=lambda item: item["transaction_date"]
        )

        dates = [
            datetime.strptime(
                item["transaction_date"],
                "%Y-%m-%d"
            )
            for item in records
        ]

        intervals = [
            (dates[i] - dates[i - 1]).days
            for i in range(1, len(dates))
        ]

        if not intervals:
            continue

        average_interval = sum(intervals) / len(intervals)

        # Identify frequency.
        if 25 <= average_interval <= 35:
            frequency = "Monthly"

            next_expected = dates[-1] + timedelta(days=30)

        elif 6 <= average_interval <= 8:
            frequency = "Weekly"

            next_expected = dates[-1] + timedelta(days=7)

        elif 12 <= average_interval <= 16:
            frequency = "Biweekly"

            next_expected = dates[-1] + timedelta(days=14)

        elif 85 <= average_interval <= 100:
            frequency = "Quarterly"

            next_expected = dates[-1] + timedelta(days=90)

        else:
            continue

        amounts = [
            float(item["amount"])
            for item in records
        ]

        average_amount = sum(amounts) / len(amounts)

        amount_difference = (
            max(amounts) - min(amounts)
        )

        # Ignore patterns with highly inconsistent amounts.
        if average_amount == 0:
            continue

        if amount_difference / average_amount > 0.15:
            continue

        recurring.append({
            "description": records[-1]["description"],
            "amount": round(average_amount, 2),
            "currency": records[-1]["currency"],
            "category": records[-1]["category"],
            "transaction_type": records[-1]["transaction_type"],
            "frequency": frequency,
            "occurrences": len(records),
            "next_expected": next_expected.strftime("%Y-%m-%d")
        })

    return recurring
