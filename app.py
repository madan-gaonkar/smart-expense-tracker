import os
import csv
from datetime import datetime, date, timedelta
from io import BytesIO, StringIO
from flask import Flask, render_template, redirect, url_for, flash, request, make_response, send_file
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import func, desc, extract
from xhtml2pdf import pisa

# Import models and forms
from models import db, Expense, Income
from forms import ExpenseForm, IncomeForm, EXPENSE_CATEGORIES, INCOME_CATEGORIES, PAYMENT_METHODS

app = Flask(__name__)

# Core Configurations
app.config['SECRET_KEY'] = 'smart_expense_tracker_secret_portfolio_key_1293812938'
csrf = CSRFProtect(app)

# Database file location: database/expense.db
db_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'database')
if not os.path.exists(db_dir):
    os.makedirs(db_dir)

app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(db_dir, 'expense.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Bind SQLAlchemy to the Flask app
db.init_app(app)

# Initialize Database Schema inside Application Context
with app.app_context():
    db.create_all()


# Inject common constants into templates
@app.context_processor
def inject_constants():
    return dict(
        expense_categories=EXPENSE_CATEGORIES,
        income_categories=INCOME_CATEGORIES,
        payment_methods=PAYMENT_METHODS
    )


# ----------------------------------------------------
# 1. USER DASHBOARD
# ----------------------------------------------------
@app.route('/')
@app.route('/dashboard')
def dashboard():
    # Total calculations
    total_income = db.session.query(func.sum(Income.amount)).scalar() or 0.0
    total_expenses = db.session.query(func.sum(Expense.amount)).scalar() or 0.0
    balance = total_income - total_expenses

    tx_count = Expense.query.count() + Income.query.count()
    max_expense = db.session.query(func.max(Expense.amount)).scalar() or 0.0
    min_expense = db.session.query(func.min(Expense.amount)).scalar() or 0.0
    avg_expense = db.session.query(func.avg(Expense.amount)).scalar() or 0.0

    stats = {
        'total_income': total_income,
        'total_expenses': total_expenses,
        'balance': balance,
        'tx_count': tx_count,
        'max_expense': max_expense,
        'min_expense': min_expense,
        'avg_expense': avg_expense
    }

    # Combined Recent Transactions (limit 8)
    expenses = Expense.query.order_by(desc(Expense.date), desc(Expense.created_at)).limit(8).all()
    incomes = Income.query.order_by(desc(Income.date), desc(Income.created_at)).limit(8).all()

    recent_transactions = []
    for exp in expenses:
        recent_transactions.append({
            'title': exp.title,
            'type': 'Expense',
            'amount': exp.amount,
            'category': exp.category,
            'date': exp.date
        })
    for inc in incomes:
        recent_transactions.append({
            'title': inc.title,
            'type': 'Income',
            'amount': inc.amount,
            'category': inc.category,
            'date': inc.date
        })

    # Sort recent transactions by date descending
    recent_transactions = sorted(recent_transactions, key=lambda x: x['date'], reverse=True)[:8]

    # Chart Data 1: Expense Categories (Doughnut)
    category_sums = db.session.query(
        Expense.category, func.sum(Expense.amount)
    ).group_by(Expense.category).all()
    
    chart_categories = {
        'labels': [row[0] for row in category_sums],
        'values': [row[1] for row in category_sums]
    }

    # Chart Data 2: Monthly Expenses last 6 months (Bar)
    # Grouping by year and month
    monthly_sums = db.session.query(
        func.strftime('%Y-%m', Expense.date).label('month'),
        func.sum(Expense.amount)
    ).group_by('month').order_by(desc('month')).limit(6).all()
    
    # Reverse to show chronological order
    monthly_sums = monthly_sums[::-1]
    
    chart_monthly = {
        'labels': [datetime.strptime(row[0], '%Y-%m').strftime('%b %Y') for row in monthly_sums],
        'values': [row[1] for row in monthly_sums]
    }

    # Chart Data 3: Income vs Expense Trend (Line)
    # We will fetch monthly income vs expense over last 6 months
    trend_income = db.session.query(
        func.strftime('%Y-%m', Income.date).label('month'),
        func.sum(Income.amount)
    ).group_by('month').order_by(desc('month')).limit(6).all()

    trend_expense = db.session.query(
        func.strftime('%Y-%m', Expense.date).label('month'),
        func.sum(Expense.amount)
    ).group_by('month').order_by(desc('month')).limit(6).all()

    # Align dates between both datasets
    all_months = sorted(list(set([row[0] for row in trend_income] + [row[0] for row in trend_expense])))[-6:]
    
    income_dict = {row[0]: row[1] for row in trend_income}
    expense_dict = {row[0]: row[1] for row in trend_expense}

    chart_trends = {
        'labels': [datetime.strptime(m, '%Y-%m').strftime('%b %Y') for m in all_months],
        'income_values': [income_dict.get(m, 0.0) for m in all_months],
        'expense_values': [expense_dict.get(m, 0.0) for m in all_months]
    }

    chart_data = {
        'categories': chart_categories,
        'monthly': chart_monthly,
        'trends': chart_trends
    }

    return render_template(
        'dashboard.html',
        stats=stats,
        recent_transactions=recent_transactions,
        chart_data=chart_data
    )


# ----------------------------------------------------
# 2. EXPENSE CRUD & LISTING
# ----------------------------------------------------
@app.route('/expenses')
def expenses():
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '').strip()
    method_filter = request.args.get('payment_method', '').strip()
    start_date_filter = request.args.get('start_date', '').strip()
    end_date_filter = request.args.get('end_date', '').strip()
    sort_by = request.args.get('sort_by', 'newest').strip()

    query = Expense.query

    # Apply search and filters
    if search_query:
        query = query.filter(Expense.title.ilike(f"%{search_query}%"))
    if category_filter:
        query = query.filter(Expense.category == category_filter)
    if method_filter:
        query = query.filter(Expense.payment_method == method_filter)
    if start_date_filter:
        try:
            start_date = datetime.strptime(start_date_filter, '%Y-%m-%d').date()
            query = query.filter(Expense.date >= start_date)
        except ValueError:
            pass
    if end_date_filter:
        try:
            end_date = datetime.strptime(end_date_filter, '%Y-%m-%d').date()
            query = query.filter(Expense.date <= end_date)
        except ValueError:
            pass

    # Sort
    if sort_by == 'oldest':
        query = query.order_by(Expense.date.asc(), Expense.created_at.asc())
    elif sort_by == 'amount_desc':
        query = query.order_by(desc(Expense.amount))
    elif sort_by == 'amount_asc':
        query = query.order_by(Expense.amount.asc())
    else:  # newest
        query = query.order_by(desc(Expense.date), desc(Expense.created_at))

    # Paginate (10 items per page)
    paginated_expenses = query.paginate(page=page, per_page=10, error_out=False)

    return render_template('expenses.html', expenses=paginated_expenses)


@app.route('/expenses/add', methods=['GET', 'POST'])
def add_expense():
    form = ExpenseForm()
    if form.validate_on_submit():
        new_expense = Expense(
            title=form.title.data.strip(),
            amount=form.amount.data,
            category=form.category.data,
            date=form.date.data,
            payment_method=form.payment_method.data,
            notes=form.notes.data.strip() if form.notes.data else None
        )
        db.session.add(new_expense)
        db.session.commit()
        flash('Expense recorded successfully!', 'success')
        return redirect(url_for('expenses'))
    
    return render_template('add_expense.html', form=form)


@app.route('/expenses/edit/<int:id>', methods=['GET', 'POST'])
def edit_expense(id):
    expense = Expense.query.get_or_404(id)
    form = ExpenseForm(obj=expense)
    
    if form.validate_on_submit():
        expense.title = form.title.data.strip()
        expense.amount = form.amount.data
        expense.category = form.category.data
        expense.date = form.date.data
        expense.payment_method = form.payment_method.data
        expense.notes = form.notes.data.strip() if form.notes.data else None
        
        db.session.commit()
        flash('Expense updated successfully!', 'success')
        return redirect(url_for('expenses'))
        
    return render_template('edit_expense.html', form=form)


@app.route('/expenses/delete/<int:id>', methods=['POST'])
def delete_expense(id):
    expense = Expense.query.get_or_404(id)
    db.session.delete(expense)
    db.session.commit()
    flash('Expense record deleted.', 'info')
    return redirect(url_for('expenses'))


# ----------------------------------------------------
# 3. INCOME CRUD & LISTING
# ----------------------------------------------------
@app.route('/income')
def income():
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '').strip()
    start_date_filter = request.args.get('start_date', '').strip()
    end_date_filter = request.args.get('end_date', '').strip()
    sort_by = request.args.get('sort_by', 'newest').strip()

    query = Income.query

    # Apply search and filters
    if search_query:
        query = query.filter(Income.title.ilike(f"%{search_query}%"))
    if category_filter:
        query = query.filter(Income.category == category_filter)
    if start_date_filter:
        try:
            start_date = datetime.strptime(start_date_filter, '%Y-%m-%d').date()
            query = query.filter(Income.date >= start_date)
        except ValueError:
            pass
    if end_date_filter:
        try:
            end_date = datetime.strptime(end_date_filter, '%Y-%m-%d').date()
            query = query.filter(Income.date <= end_date)
        except ValueError:
            pass

    # Sort
    if sort_by == 'oldest':
        query = query.order_by(Income.date.asc(), Income.created_at.asc())
    elif sort_by == 'amount_desc':
        query = query.order_by(desc(Income.amount))
    elif sort_by == 'amount_asc':
        query = query.order_by(Income.amount.asc())
    else:  # newest
        query = query.order_by(desc(Income.date), desc(Income.created_at))

    # Paginate
    paginated_income = query.paginate(page=page, per_page=10, error_out=False)

    return render_template('income.html', income=paginated_income)


@app.route('/income/add', methods=['GET', 'POST'])
def add_income():
    form = IncomeForm()
    if form.validate_on_submit():
        new_income = Income(
            title=form.title.data.strip(),
            amount=form.amount.data,
            category=form.category.data,
            date=form.date.data,
            notes=form.notes.data.strip() if form.notes.data else None
        )
        db.session.add(new_income)
        db.session.commit()
        flash('Income recorded successfully!', 'success')
        return redirect(url_for('income'))
        
    return render_template('add_income.html', form=form)


@app.route('/income/edit/<int:id>', methods=['GET', 'POST'])
def edit_income(id):
    income = Income.query.get_or_404(id)
    form = IncomeForm(obj=income)
    
    if form.validate_on_submit():
        income.title = form.title.data.strip()
        income.amount = form.amount.data
        income.category = form.category.data
        income.date = form.date.data
        income.notes = form.notes.data.strip() if form.notes.data else None
        
        db.session.commit()
        flash('Income updated successfully!', 'success')
        return redirect(url_for('income'))
        
    return render_template('edit_income.html', form=form)


@app.route('/income/delete/<int:id>', methods=['POST'])
def delete_income(id):
    income = Income.query.get_or_404(id)
    db.session.delete(income)
    db.session.commit()
    flash('Income record deleted.', 'info')
    return redirect(url_for('income'))


# ----------------------------------------------------
# 4. REPORTS GENERATOR
# ----------------------------------------------------
@app.route('/reports')
def reports():
    # Retrieve active month filter (format: YYYY-MM) - defaults to current month
    default_month = date.today().strftime('%Y-%m')
    selected_month = request.args.get('month', default_month)
    
    # Try parsing month
    try:
        dt_month = datetime.strptime(selected_month, '%Y-%m')
        year = dt_month.year
        month = dt_month.month
        selected_month_name = dt_month.strftime('%B %Y')
    except ValueError:
        selected_month = default_month
        year = date.today().year
        month = date.today().month
        selected_month_name = date.today().strftime('%B %Y')

    # 1. Total income and expense for the selected period
    period_income = db.session.query(func.sum(Income.amount)).filter(
        extract('year', Income.date) == year,
        extract('month', Income.date) == month
    ).scalar() or 0.0

    period_expenses = db.session.query(func.sum(Expense.amount)).filter(
        extract('year', Expense.date) == year,
        extract('month', Expense.date) == month
    ).scalar() or 0.0

    period_stats = {
        'income': period_income,
        'expenses': period_expenses,
        'savings': period_income - period_expenses
    }

    # 2. Category-wise breakdown for Expenses
    category_summary = db.session.query(
        Expense.category, func.sum(Expense.amount)
    ).filter(
        extract('year', Expense.date) == year,
        extract('month', Expense.date) == month
    ).group_by(Expense.category).all()

    category_report = []
    for cat, total in category_summary:
        percentage = (total / period_expenses * 100) if period_expenses > 0 else 0
        category_report.append({
            'category': cat,
            'total': total,
            'percentage': percentage
        })
    # Sort by amount descending
    category_report = sorted(category_report, key=lambda x: x['total'], reverse=True)

    # 3. Category-wise breakdown for Income
    income_summary = db.session.query(
        Income.category, func.sum(Income.amount)
    ).filter(
        extract('year', Income.date) == year,
        extract('month', Income.date) == month
    ).group_by(Income.category).all()

    income_report = []
    for cat, total in income_summary:
        percentage = (total / period_income * 100) if period_income > 0 else 0
        income_report.append({
            'category': cat,
            'total': total,
            'percentage': percentage
        })
    income_report = sorted(income_report, key=lambda x: x['total'], reverse=True)

    # 4. Historical Monthly report (last 6 months overview)
    monthly_summary_report = []
    today = date.today()
    for i in range(5, -1, -1):
        # Calculate months offset
        temp_date = today - timedelta(days=i*30)
        t_year = temp_date.year
        t_month = temp_date.month
        month_label = temp_date.strftime('%B %Y')

        inc_total = db.session.query(func.sum(Income.amount)).filter(
            extract('year', Income.date) == t_year,
            extract('month', Income.date) == t_month
        ).scalar() or 0.0

        exp_total = db.session.query(func.sum(Expense.amount)).filter(
            extract('year', Expense.date) == t_year,
            extract('month', Expense.date) == t_month
        ).scalar() or 0.0

        monthly_summary_report.append({
            'month_name': month_label,
            'income': inc_total,
            'expenses': exp_total,
            'savings': inc_total - exp_total
        })

    return render_template(
        'reports.html',
        selected_month=selected_month,
        selected_month_name=selected_month_name,
        period_stats=period_stats,
        category_report=category_report,
        income_report=income_report,
        monthly_summary_report=monthly_summary_report
    )


# ----------------------------------------------------
# 5. BONUS: EXPORTS (CSV)
# ----------------------------------------------------
@app.route('/export/csv/<string:type>')
def export_csv(type):
    si = StringIO()
    cw = csv.writer(si)

    if type == 'expenses':
        # Header
        cw.writerow(['ID', 'Title', 'Amount', 'Category', 'Date', 'Payment Method', 'Notes', 'Created At'])
        records = Expense.query.order_by(Expense.date.desc()).all()
        for r in records:
            cw.writerow([r.id, r.title, r.amount, r.category, r.date.strftime('%Y-%m-%d'), r.payment_method, r.notes or '', r.created_at])
        
        filename = f"expenses_export_{date.today().strftime('%Y-%m-%d')}.csv"
    else:  # income
        cw.writerow(['ID', 'Title', 'Amount', 'Category', 'Date', 'Notes', 'Created At'])
        records = Income.query.order_by(Income.date.desc()).all()
        for r in records:
            cw.writerow([r.id, r.title, r.amount, r.category, r.date.strftime('%Y-%m-%d'), r.notes or '', r.created_at])
        
        filename = f"income_export_{date.today().strftime('%Y-%m-%d')}.csv"

    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = f"attachment; filename={filename}"
    output.headers["Content-type"] = "text/csv"
    return output


# ----------------------------------------------------
# 6. BONUS: EXPORTS (PDF generation via xhtml2pdf)
# ----------------------------------------------------
@app.route('/export/pdf')
def export_pdf():
    # Month parsing
    default_month = date.today().strftime('%Y-%m')
    selected_month = request.args.get('month', default_month)
    try:
        dt_month = datetime.strptime(selected_month, '%Y-%m')
        year = dt_month.year
        month = dt_month.month
        selected_month_name = dt_month.strftime('%B %Y')
    except ValueError:
        selected_month_name = date.today().strftime('%B %Y')
        year = date.today().year
        month = date.today().month

    # Generate data structure specifically formatted for the PDF template
    expenses = Expense.query.filter(
        extract('year', Expense.date) == year,
        extract('month', Expense.date) == month
    ).order_by(Expense.date.asc()).all()

    income = Income.query.filter(
        extract('year', Income.date) == year,
        extract('month', Income.date) == month
    ).order_by(Income.date.asc()).all()

    total_income = sum(item.amount for item in income)
    total_expense = sum(item.amount for item in expenses)
    net_savings = total_income - total_expense

    # Renders template inside standard layout
    html = render_template(
        'layout.html',
        layout_content=f"""
        <div style="padding: 20px; font-family: sans-serif;">
            <h2 style="text-align: center; color: #4f46e5;">Smart Expense Tracker Report</h2>
            <h4 style="text-align: center; color: #64748b; margin-bottom: 30px;">Report Period: {selected_month_name}</h4>
            
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 25px;">
                <tr style="background-color: #f8fafc;">
                    <th style="padding: 10px; border: 1px solid #e2e8f0; text-align: left;">Metric</th>
                    <th style="padding: 10px; border: 1px solid #e2e8f0; text-align: right;">Total Amount</th>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #e2e8f0;">Total Period Income</td>
                    <td style="padding: 10px; border: 1px solid #e2e8f0; text-align: right; color: green; font-weight: bold;">${total_income:.2f}</td>
                </tr>
                <tr>
                    <td style="padding: 10px; border: 1px solid #e2e8f0;">Total Period Expenses</td>
                    <td style="padding: 10px; border: 1px solid #e2e8f0; text-align: right; color: red; font-weight: bold;">-${total_expense:.2f}</td>
                </tr>
                <tr style="background-color: #f1f5f9;">
                    <td style="padding: 10px; border: 1px solid #e2e8f0; font-weight: bold;">Net Savings</td>
                    <td style="padding: 10px; border: 1px solid #e2e8f0; text-align: right; font-weight: bold; color: {'#4f46e5' if net_savings >= 0 else 'red'};">${net_savings:.2f}</td>
                </tr>
            </table>

            <h3>Expenses Detail</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 25px;">
                <thead>
                    <tr style="background-color: #f8fafc;">
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: left;">Date</th>
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: left;">Title</th>
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: left;">Category</th>
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: left;">Method</th>
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: right;">Amount</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(f'''
                    <tr>
                        <td style="padding: 8px; border: 1px solid #e2e8f0;">{e.date.strftime('%Y-%m-%d')}</td>
                        <td style="padding: 8px; border: 1px solid #e2e8f0;">{e.title}</td>
                        <td style="padding: 8px; border: 1px solid #e2e8f0;">{e.category}</td>
                        <td style="padding: 8px; border: 1px solid #e2e8f0;">{e.payment_method}</td>
                        <td style="padding: 8px; border: 1px solid #e2e8f0; text-align: right; color: red;">-${e.amount:.2f}</td>
                    </tr>
                    ''' for e in expenses) if expenses else '<tr><td colspan="5" style="text-align:center; padding: 10px;">No expenses for this period.</td></tr>'}
                </tbody>
            </table>

            <h3>Income Detail</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background-color: #f8fafc;">
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: left;">Date</th>
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: left;">Title</th>
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: left;">Category</th>
                        <th style="padding: 8px; border: 1px solid #e2e8f0; text-align: right;">Amount</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(f'''
                    <tr>
                        <td style="padding: 8px; border: 1px solid #e2e8f0;">{i.date.strftime('%Y-%m-%d')}</td>
                        <td style="padding: 8px; border: 1px solid #e2e8f0;">{i.title}</td>
                        <td style="padding: 8px; border: 1px solid #e2e8f0;">{i.category}</td>
                        <td style="padding: 8px; border: 1px solid #e2e8f0; text-align: right; color: green;">+${i.amount:.2f}</td>
                    </tr>
                    ''' for i in income) if income else '<tr><td colspan="4" style="text-align:center; padding: 10px;">No income for this period.</td></tr>'}
                </tbody>
            </table>
        </div>
        """
    )

    # Render HTML string into raw PDF bytes
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("utf-8")), result)

    if not pdf.err:
        pdf_data = result.getvalue()
        response = make_response(pdf_data)
        filename = f"report_{selected_month}.pdf"
        response.headers['Content-Disposition'] = f"attachment; filename={filename}"
        response.headers['Content-Type'] = 'application/pdf'
        return response

    flash('Error generating PDF report.', 'error')
    return redirect(url_for('reports'))


# ----------------------------------------------------
# APPLICATION RUNNER
# ----------------------------------------------------
if __name__ == '__main__':
    # Run the application locally
    app.run(debug=True, port=5000)
