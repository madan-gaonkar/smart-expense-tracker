# Smart Expense Tracker

A modern, full-stack, responsive financial tracking web application built with Python Flask, SQLite, SQLAlchemy, and Bootstrap 5. It tracks income and expenses, calculates dynamic statistics, aggregates trends using Chart.js, and provides custom CSV exports and PDF report generation.

This application is designed as a portfolio-grade project for resume demonstration, showing proper software design, robust input validation, clean templates, database relationships, and professional code standards.

---

## Features

### 📊 Dashboard & Dynamic Statistics
- **Financial Cards**: Total Income, Total Expenses, Current Balance, Average Transaction Value, Maximum and Minimum expense details.
- **Dynamic Charts (Chart.js)**:
  - Category Breakdown (Doughnut Chart)
  - Monthly Distribution (Bar Chart)
  - Income vs Expense Trends (Line Chart with smooth cubic-bezier transitions)
- **Automatic Grid Adjustment**: Chart guidelines automatically swap colors and styles when switching dark/light themes.

### 💸 Core Operations (CRUD)
- **Expense Management**: Complete CRUD operations including title, amount, category, date, payment method, and descriptive notes.
- **Income Management**: Complete CRUD operations including title, amount, category, date, and notes.
- **Robust Field Validation**: Built with Flask-WTF; enforces positive values, fields size checks, valid dates, and renders instant bootstrap validation feedback.

### 🔍 Advanced Search & Filter Options
- **Multi-parameter Queries**: Search transactions by title, filter by category, payment method, and specific start/end date ranges.
- **Flexible Sorting**: Sort transactions by newest first, oldest first, lowest amount, or highest amount.
- **Pagination**: Structured pagination for both expenses and income tables (limits list to 10 rows per page to save network bandwidth).

### 📈 Financial Reports & Exports (Bonus)
- **Monthly Breakdowns**: Detailed summaries showing income, expenses, and savings rate for any chosen month.
- **CSV Data Exporting**: Standardized streaming export for expenses and income datasets.
- **PDF Report Downloads**: Automated generation of monthly reports (layout, details, metrics) converted directly to printable PDFs using `xhtml2pdf`.

### 🌓 Premium UX Extras
- **Dark Mode**: Smooth dark theme toggle which persists via `localStorage` and adjusts Chart.js canvas elements programmatically.
- **Loading Overlay**: Soft blur and animated loading spinner displayed upon operations (avoids double submission).
- **Responsive Navigation**: Retractable side navigation optimized for mobile devices.
- **Alert Dissolving**: Standard Bootstrap notifications that automatically fade out.

---

## Technologies Used

- **Backend**: Python 3, Flask 3.0, SQLAlchemy ORM
- **Database**: SQLite 3
- **Frontend**: HTML5, CSS3 (Vanilla Custom Layout), Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4
- **Forms & Validation**: Flask-WTF, WTForms
- **Reports**: xhtml2pdf, reportlab

---

## Folder Structure

```text
expense_tracker/
│
├── app.py                # Main Application Controller & Routes
├── models.py             # SQLAlchemy Database Models (Expense, Income)
├── forms.py              # WTForms classes & validation patterns
├── requirements.txt      # Project library dependencies
├── README.md             # Project Documentation
├── .gitignore            # Git exclusion guidelines
│
├── database/
│   └── expense.db        # SQLite database (auto-generated on app startup)
│
├── static/
│   ├── css/
│   │   └── style.css     # CSS Custom Variables, Layout & Dark Mode
│   └── js/
│       └── main.js      # Dark Mode, Mobile toggle & overlays handler
│
└── templates/
    ├── layout.html       # Master html headers wrapper
    ├── base.html         # Common shell layout (sidebar, topbar, alerts)
    ├── dashboard.html    # Home overview + charts scripts
    ├── expenses.html     # Expenses table + filter panel
    ├── income.html       # Income table + filter panel
    ├── add_expense.html  # Expense insertion form
    ├── edit_expense.html # Expense modification form
    ├── add_income.html   # Income insertion form
    ├── edit_income.html  # Income modification form
    └── reports.html      # Monthly reports + action links
```

---

## Installation & Local Startup

Follow these steps to run the application on your computer:

### 1. Clone the repository
```bash
git clone <your-repository-url>
cd expensetracker
```

### 2. Create a Virtual Environment
Using Python 3, create a virtual environment to isolate project packages:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Database Setup & Run the App
SQLite is completely serverless. The application is configured to automatically create the `database/expense.db` file and execute table migrations the first time it starts.
```bash
python app.py
```

### 5. Access the Web App
Open your web browser and navigate to:
```text
http://127.0.0.1:5000/
```

---

## Deploying to Production (Render)

1. **Commit and Push**: Ensure all changes are committed and pushed to your GitHub repository.
2. **Create Web Service on Render**:
   - Link your GitHub account and select this repository.
3. **Environment Settings**:
   - **Environment**: `Python`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app` (You may want to add `gunicorn` to your requirements if deploying to Render, or run standard `python app.py`).
4. **Environment Variables**:
   - Add `PYTHON_VERSION` = `3.10` or higher.
   - Add `SECRET_KEY` = a long random string.
5. **Persistent Disk (Optional)**:
   - Since SQLite is a file-based database, files are destroyed on container restarts on Render. To persist your data, mount a Disk on Render at `/opt/render/project/src/database` or set up PostgreSQL database instead using Flask-SQLAlchemy configs.

---

## Future Improvements

1. **User Authentication**: Implement registration, password hashing, and user accounts so each user has separate data.
2. **Category Customization**: Allow users to add, rename, or delete their own custom transaction categories.
3. **Recurring Transactions**: Automatically log recurring expenses (subscriptions, rent) or income (salary) on a schedule.
4. **Budget Setting**: Enforce monthly budget thresholds and display warning meters when user reaches 80% limit.
5. **Multi-currency Support**: Auto-conversion of transactions into selected base currencies using free exchange rates API.

---

## License

This project is open-source and available under the [MIT License](LICENSE).
