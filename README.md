# Personal Expense Tracker

A clean, dependency-free command-line application for recording and reviewing daily expenses. The tracker stores data locally in JSON, supports editing and deletion, provides category and monthly summaries, and can export records to CSV.

## Features

- Add an expense with a date, category, amount, and optional description
- View all expenses in a readable table, sorted by newest date
- Search by category or description and filter by date range
- Edit existing expense records
- Delete records with confirmation
- View total spending, average transaction value, category shares, and monthly totals
- Export all records to `expenses_export.csv`
- Store data automatically in `expenses.json`
- Migrate older records by adding unique IDs automatically
- Protect data with atomic file saving and corrupt-file backup
- Validate dates, required fields, and positive amounts
- Exit safely with `Ctrl+C` or `Ctrl+D`

## Requirements

- Python 3.9 or newer
- No third-party packages

Check your Python version:

```bash
python --version
```

On some systems, use:

```bash
python3 --version
```

## Installation

Clone the repository and enter the project directory:

```bash
git clone https://github.com/shawnazd/personal-expense-tracker.git
cd personal-expense-tracker
```

No package installation is required.

## Run the Application

```bash
python expense_tracker.py
```

Or:

```bash
python3 expense_tracker.py
```

The program creates `expenses.json` in the same directory as `expense_tracker.py` when the first expense is saved.

## Main Menu

```text
=== Personal Expense Tracker ===
1. Add expense
2. View all expenses
3. Search/filter expenses
4. Edit expense
5. Delete expense
6. View spending summary
7. Export to CSV
8. Exit
```

## How to Use

### Add an expense

Choose option `1`, then enter:

- Date in `YYYY-MM-DD` format, or leave it blank to use today
- A non-empty category
- An amount greater than zero
- An optional description

Commas are accepted in amounts, so both `2500` and `2,500.50` are valid.

### Search and filter

Choose option `3` to search category and description text. You can also enter an optional start date and end date. Leave any field blank when you do not want to apply that filter.

### Edit an expense

Choose option `4`, select a row number, and enter replacement values. Press Enter to keep the current value. For the description, enter `-` to clear it.

### Delete an expense

Choose option `5`, select a row number, and confirm the deletion. The record is not removed unless you enter `y` or `yes`.

### View summaries

Choose option `6` to see:

- Number of transactions
- Total amount spent
- Average expense amount
- Spending by category with percentage share
- Spending by month

### Export to CSV

Choose option `7` to create `expenses_export.csv`. The exported file uses UTF-8 encoding and can be opened in Excel, Google Sheets, or other spreadsheet applications.

## Data Format

Expenses are stored in `expenses.json`:

```json
[
  {
    "id": "7f4c2a91",
    "date": "2026-08-06",
    "category": "Food",
    "amount": 250.0,
    "description": "Lunch"
  },
  {
    "id": "b1d98e40",
    "date": "2026-08-05",
    "category": "Transport",
    "amount": 80.0,
    "description": "Bus fare"
  }
]
```

Do not change the JSON structure manually while the application is running.

## Data Safety

The application writes changes to a temporary file before replacing `expenses.json`. This reduces the risk of leaving a partially written data file.

When invalid JSON is detected, the original file is preserved with a timestamped name similar to:

```text
expenses.corrupt-20260806-081500.json
```

The application then starts with an empty expense list instead of silently overwriting the damaged file.

## Project Structure

```text
personal-expense-tracker/
├── expense_tracker.py
├── README.md
├── expenses.json          # created automatically
└── expenses_export.csv    # created when exported
```

## Suggested `.gitignore`

To keep personal financial data out of Git, add the following entries to `.gitignore`:

```gitignore
expenses.json
expenses_export.csv
expenses.corrupt-*.json
__pycache__/
```

## Troubleshooting

**`python` is not recognized**

Install Python from the official Python website and ensure Python is added to your system PATH. You can also try the `python3` command.

**The terminal cannot display emoji correctly**

The application still works. Use a modern UTF-8 terminal such as Windows Terminal, PowerShell, macOS Terminal, or a current Linux terminal.

**A corrupt backup file was created**

Open the backup file in a text editor and repair the JSON if the old records are important. Do not rename it back to `expenses.json` until the JSON is valid.

## License

This project is open source and available for personal and educational use.
