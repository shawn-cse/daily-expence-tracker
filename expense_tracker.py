"""A simple, dependency-free command-line personal expense tracker."""

from __future__ import annotations

import csv
import json
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

APP_TITLE = "Personal Expense Tracker"
DATE_FORMAT = "%Y-%m-%d"
DATA_FILE = Path(__file__).with_name("expenses.json")
CSV_FILE = Path(__file__).with_name("expenses_export.csv")

Expense = Dict[str, Any]


def generate_id() -> str:
    """Return a short unique identifier for an expense."""
    return uuid4().hex[:8]


def normalize_expense(raw: Any) -> Expense:
    """Validate and normalize one expense loaded from JSON."""
    if not isinstance(raw, dict):
        raise ValueError("Expense must be a JSON object.")

    date_value = str(raw.get("date", "")).strip()
    datetime.strptime(date_value, DATE_FORMAT)

    category = str(raw.get("category", "")).strip()
    if not category:
        raise ValueError("Category cannot be empty.")

    amount = round(float(raw.get("amount")), 2)
    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    description = str(raw.get("description", "")).strip()
    expense_id = str(raw.get("id", "")).strip() or generate_id()

    return {
        "id": expense_id,
        "date": date_value,
        "category": category,
        "amount": amount,
        "description": description,
    }


def backup_corrupt_file() -> Optional[Path]:
    """Rename an unreadable data file so the original content is preserved."""
    if not DATA_FILE.exists():
        return None

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = DATA_FILE.with_name(f"expenses.corrupt-{timestamp}.json")
    try:
        DATA_FILE.replace(backup_path)
        return backup_path
    except OSError:
        return None


def load_expenses() -> List[Expense]:
    """Load expenses safely, migrate older records, and skip invalid entries."""
    if not DATA_FILE.exists():
        return []

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            raw_data = json.load(file)
    except json.JSONDecodeError:
        backup_path = backup_corrupt_file()
        print("\n⚠️  The data file contained invalid JSON.")
        if backup_path:
            print(f"A backup was created at: {backup_path.name}")
        return []
    except OSError as error:
        print(f"\n❌ Could not read {DATA_FILE.name}: {error}")
        return []

    if not isinstance(raw_data, list):
        backup_path = backup_corrupt_file()
        print("\n⚠️  The data file had an invalid structure; a list was expected.")
        if backup_path:
            print(f"A backup was created at: {backup_path.name}")
        return []

    expenses: List[Expense] = []
    skipped = 0
    migrated = False

    for raw_expense in raw_data:
        try:
            normalized = normalize_expense(raw_expense)
            expenses.append(normalized)
            if isinstance(raw_expense, dict) and raw_expense.get("id") != normalized["id"]:
                migrated = True
        except (TypeError, ValueError):
            skipped += 1

    if skipped:
        print(f"\n⚠️  Skipped {skipped} invalid expense record(s).")

    if migrated and expenses:
        save_expenses(expenses)

    return expenses


def save_expenses(expenses: List[Expense]) -> bool:
    """Save expenses atomically to reduce the chance of data corruption."""
    temporary_file = DATA_FILE.with_suffix(".tmp")

    try:
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(expenses, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(temporary_file, DATA_FILE)
        return True
    except OSError as error:
        print(f"\n❌ Could not save expenses: {error}")
        try:
            temporary_file.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def prompt_date(prompt: str, default: Optional[str] = None) -> str:
    """Prompt until the user enters a valid ISO date."""
    while True:
        value = input(prompt).strip()
        if not value:
            return default or datetime.today().strftime(DATE_FORMAT)

        try:
            datetime.strptime(value, DATE_FORMAT)
            return value
        except ValueError:
            print("Invalid date. Use YYYY-MM-DD, for example 2026-08-06.")


def prompt_optional_date(prompt: str) -> Optional[str]:
    """Prompt for an optional ISO date."""
    while True:
        value = input(prompt).strip()
        if not value:
            return None
        try:
            datetime.strptime(value, DATE_FORMAT)
            return value
        except ValueError:
            print("Invalid date. Use YYYY-MM-DD or leave it blank.")


def prompt_required_text(prompt: str, default: Optional[str] = None) -> str:
    """Prompt until non-empty text is entered."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        if default is not None:
            return default
        print("This field cannot be empty.")


def prompt_amount(prompt: str, default: Optional[float] = None) -> float:
    """Prompt until a positive numeric amount is entered."""
    while True:
        value = input(prompt).strip().replace(",", "")
        if not value and default is not None:
            return default

        try:
            amount = round(float(value), 2)
            if amount <= 0:
                raise ValueError
            return amount
        except ValueError:
            print("Invalid amount. Enter a number greater than zero.")


def shorten(value: Any, max_length: int) -> str:
    """Shorten long table values so terminal output stays readable."""
    text = str(value)
    if len(text) <= max_length:
        return text
    return f"{text[: max_length - 1]}…"


def print_table(rows: List[List[Any]], headers: List[str]) -> None:
    """Print rows as a simple aligned terminal table."""
    if not rows:
        print("No data to display.")
        return

    max_widths = [5, 12, 20, 14, 42]
    prepared_rows: List[List[str]] = []

    for row in rows:
        prepared_rows.append(
            [
                shorten(value, max_widths[index] if index < len(max_widths) else 30)
                for index, value in enumerate(row)
            ]
        )

    widths = [len(header) for header in headers]
    for row in prepared_rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))

    separator = "-+-".join("-" * width for width in widths)
    print(" | ".join(f"{header:<{widths[index]}}" for index, header in enumerate(headers)))
    print(separator)
    for row in prepared_rows:
        print(" | ".join(f"{value:<{widths[index]}}" for index, value in enumerate(row)))


def sorted_expenses(expenses: List[Expense]) -> List[Expense]:
    """Return expenses ordered by newest date first."""
    return sorted(expenses, key=lambda item: (item["date"], item["id"]), reverse=True)


def display_expenses(expenses: List[Expense], heading: str = "Expenses") -> None:
    """Display expenses and their combined total."""
    if not expenses:
        print("\nNo expenses found.")
        return

    ordered = sorted_expenses(expenses)
    rows = [
        [
            index,
            expense["date"],
            expense["category"],
            f"{expense['amount']:,.2f}",
            expense["description"] or "—",
        ]
        for index, expense in enumerate(ordered, start=1)
    ]

    print(f"\n{heading}")
    print_table(rows, ["No.", "Date", "Category", "Amount", "Description"])
    print(f"\nTotal: {sum(expense['amount'] for expense in ordered):,.2f}")


def add_expense() -> None:
    """Collect and save a new expense."""
    print("\nAdd Expense")
    date_value = prompt_date("Date (YYYY-MM-DD, blank = today): ")
    category = prompt_required_text("Category: ").title()
    amount = prompt_amount("Amount: ")
    description = input("Description (optional): ").strip()

    expenses = load_expenses()
    expenses.append(
        {
            "id": generate_id(),
            "date": date_value,
            "category": category,
            "amount": amount,
            "description": description,
        }
    )

    if save_expenses(expenses):
        print("✅ Expense added successfully.")


def view_expenses() -> None:
    """Display every saved expense."""
    display_expenses(load_expenses(), "All Expenses")


def choose_expense(expenses: List[Expense], action: str) -> Optional[Expense]:
    """Display expenses and let the user select one by row number."""
    if not expenses:
        print("\nNo expenses found.")
        return None

    ordered = sorted_expenses(expenses)
    display_expenses(ordered, f"Select an expense to {action}")

    while True:
        value = input("Enter row number (blank = cancel): ").strip()
        if not value:
            return None
        try:
            index = int(value)
            if 1 <= index <= len(ordered):
                return ordered[index - 1]
        except ValueError:
            pass
        print(f"Enter a number from 1 to {len(ordered)}, or leave blank to cancel.")


def edit_expense() -> None:
    """Edit an existing expense."""
    expenses = load_expenses()
    selected = choose_expense(expenses, "edit")
    if selected is None:
        return

    print("\nPress Enter to keep the current value.")
    new_date = prompt_date(f"Date [{selected['date']}]: ", selected["date"])
    new_category = prompt_required_text(
        f"Category [{selected['category']}]: ", selected["category"]
    ).title()
    new_amount = prompt_amount(f"Amount [{selected['amount']:.2f}]: ", selected["amount"])
    description_input = input(
        f"Description [{selected['description'] or 'empty'}] (type - to clear): "
    ).strip()

    if description_input == "-":
        new_description = ""
    elif description_input:
        new_description = description_input
    else:
        new_description = selected["description"]

    for expense in expenses:
        if expense["id"] == selected["id"]:
            expense.update(
                {
                    "date": new_date,
                    "category": new_category,
                    "amount": new_amount,
                    "description": new_description,
                }
            )
            break

    if save_expenses(expenses):
        print("✅ Expense updated successfully.")


def delete_expense() -> None:
    """Delete an expense after confirmation."""
    expenses = load_expenses()
    selected = choose_expense(expenses, "delete")
    if selected is None:
        return

    confirmation = input(
        f"Delete {selected['category']} expense of {selected['amount']:,.2f}? (y/N): "
    ).strip().lower()
    if confirmation not in {"y", "yes"}:
        print("Deletion cancelled.")
        return

    updated = [expense for expense in expenses if expense["id"] != selected["id"]]
    if save_expenses(updated):
        print("✅ Expense deleted successfully.")


def search_expenses() -> None:
    """Search by text and optionally filter by a date range."""
    expenses = load_expenses()
    if not expenses:
        print("\nNo expenses found.")
        return

    keyword = input("Keyword in category/description (blank = any): ").strip().lower()
    start_date = prompt_optional_date("Start date (YYYY-MM-DD, optional): ")
    end_date = prompt_optional_date("End date (YYYY-MM-DD, optional): ")

    if start_date and end_date and start_date > end_date:
        start_date, end_date = end_date, start_date
        print("Start and end dates were swapped to form a valid range.")

    filtered: List[Expense] = []
    for expense in expenses:
        searchable_text = f"{expense['category']} {expense['description']}".lower()
        matches_keyword = not keyword or keyword in searchable_text
        matches_start = not start_date or expense["date"] >= start_date
        matches_end = not end_date or expense["date"] <= end_date
        if matches_keyword and matches_start and matches_end:
            filtered.append(expense)

    display_expenses(filtered, "Search Results")


def view_summary() -> None:
    """Display overall, category, and monthly spending summaries."""
    expenses = load_expenses()
    if not expenses:
        print("\nNo expenses to summarize.")
        return

    category_totals: Dict[str, float] = defaultdict(float)
    monthly_totals: Dict[str, float] = defaultdict(float)

    for expense in expenses:
        category_totals[expense["category"]] += expense["amount"]
        monthly_totals[expense["date"][:7]] += expense["amount"]

    total = sum(expense["amount"] for expense in expenses)
    average = total / len(expenses)

    print("\nSpending Overview")
    print(f"Transactions: {len(expenses)}")
    print(f"Total spent:  {total:,.2f}")
    print(f"Average:      {average:,.2f}")

    category_rows = [
        [category, f"{amount:,.2f}", f"{(amount / total) * 100:.1f}%"]
        for category, amount in sorted(
            category_totals.items(), key=lambda item: item[1], reverse=True
        )
    ]
    print("\nSummary by Category")
    print_table(category_rows, ["Category", "Total", "Share"])

    monthly_rows = [
        [month, f"{amount:,.2f}"]
        for month, amount in sorted(monthly_totals.items(), reverse=True)
    ]
    print("\nSummary by Month")
    print_table(monthly_rows, ["Month", "Total"])


def export_to_csv() -> None:
    """Export all expenses to a CSV file."""
    expenses = sorted_expenses(load_expenses())
    if not expenses:
        print("\nNo expenses to export.")
        return

    try:
        with CSV_FILE.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["id", "date", "category", "amount", "description"],
            )
            writer.writeheader()
            writer.writerows(expenses)
        print(f"✅ Exported {len(expenses)} expense(s) to {CSV_FILE.name}.")
    except OSError as error:
        print(f"❌ Could not export CSV: {error}")


def print_menu() -> None:
    """Print the main menu."""
    print(f"\n=== {APP_TITLE} ===")
    print("1. Add expense")
    print("2. View all expenses")
    print("3. Search/filter expenses")
    print("4. Edit expense")
    print("5. Delete expense")
    print("6. View spending summary")
    print("7. Export to CSV")
    print("8. Exit")


def menu() -> None:
    """Run the interactive application menu."""
    actions = {
        "1": add_expense,
        "2": view_expenses,
        "3": search_expenses,
        "4": edit_expense,
        "5": delete_expense,
        "6": view_summary,
        "7": export_to_csv,
    }

    while True:
        print_menu()
        choice = input("Choose an option: ").strip()

        if choice == "8":
            print("Goodbye!")
            return

        action = actions.get(choice)
        if action:
            action()
        else:
            print("Invalid choice. Enter a number from 1 to 8.")


def main() -> None:
    """Application entry point with graceful interruption handling."""
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")


if __name__ == "__main__":
    main()
