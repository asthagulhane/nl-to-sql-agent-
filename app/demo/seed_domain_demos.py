"""Create deterministic synthetic HR, finance and customer-operations demo databases.

Run from the repository root:
    python app/demo/seed_domain_demos.py

All records are synthetic. Existing sample.db and retail demo data are untouched.
"""
from datetime import date, timedelta
from pathlib import Path
import random
import sqlite3

OUTPUT_DIR = Path(__file__).resolve().parent
BASE_DATE = date(2026, 11, 30)


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA journal_mode=DELETE")
    return connection


def build_hr() -> dict[str, int]:
    rng = random.Random(20261202)
    path = OUTPUT_DIR / "hr_analytics.db"
    connection = connect(path)
    try:
        connection.executescript("""
            CREATE TABLE employees (
                employee_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                job_title TEXT NOT NULL,
                salary INTEGER NOT NULL,
                hire_date TEXT NOT NULL,
                location TEXT NOT NULL
            );
            CREATE TABLE attendance (
                attendance_id INTEGER PRIMARY KEY,
                employee_id INTEGER NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL,
                hours_worked REAL NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
            );
            CREATE TABLE performance_reviews (
                review_id INTEGER PRIMARY KEY,
                employee_id INTEGER NOT NULL,
                review_period TEXT NOT NULL,
                rating INTEGER NOT NULL,
                goal_completion REAL NOT NULL,
                FOREIGN KEY(employee_id) REFERENCES employees(employee_id)
            );
            CREATE INDEX idx_employees_department ON employees(department);
            CREATE INDEX idx_attendance_date ON attendance(attendance_date);
            CREATE INDEX idx_reviews_employee ON performance_reviews(employee_id);
        """)
        departments = ["Engineering", "Sales", "Marketing", "Operations", "People", "Finance"]
        titles = ["Analyst", "Associate", "Senior Associate", "Manager", "Specialist", "Lead"]
        locations = ["Pune", "Nagpur", "Hyderabad", "Bengaluru", "Remote"]
        employees = []
        for employee_id in range(1, 251):
            employees.append((
                employee_id, f"Employee {employee_id:03d}", rng.choice(departments),
                rng.choice(titles), rng.randint(320000, 2400000),
                (BASE_DATE - timedelta(days=rng.randint(30, 3200))).isoformat(),
                rng.choice(locations),
            ))
        connection.executemany("INSERT INTO employees VALUES (?, ?, ?, ?, ?, ?, ?)", employees)
        attendance = []
        attendance_id = 1
        for employee_id in range(1, 251):
            for day_offset in range(1, 9):
                workday = BASE_DATE - timedelta(days=day_offset * 7)
                status = rng.choices(["present", "remote", "leave", "absent"], weights=[65, 25, 8, 2])[0]
                attendance.append((attendance_id, employee_id, workday.isoformat(), status, round(rng.uniform(6, 9), 1)))
                attendance_id += 1
        connection.executemany("INSERT INTO attendance VALUES (?, ?, ?, ?, ?)", attendance)
        reviews = []
        review_id = 1
        for employee_id in range(1, 251):
            for period in ("2025-H2", "2026-H1"):
                reviews.append((review_id, employee_id, period, rng.randint(1, 5), round(rng.uniform(0.45, 1.0), 2)))
                review_id += 1
        connection.executemany("INSERT INTO performance_reviews VALUES (?, ?, ?, ?, ?)", reviews)
        connection.commit()
        return {"employees": len(employees), "attendance": len(attendance), "performance_reviews": len(reviews)}
    finally:
        connection.close()


def build_finance() -> dict[str, int]:
    rng = random.Random(20261130)
    path = OUTPUT_DIR / "finance_analytics.db"
    connection = connect(path)
    try:
        connection.executescript("""
            CREATE TABLE transactions (
                transaction_id INTEGER PRIMARY KEY,
                transaction_date TEXT NOT NULL,
                department TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                status TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                cost_center TEXT NOT NULL
            );
            CREATE TABLE department_budgets (
                budget_id INTEGER PRIMARY KEY,
                month TEXT NOT NULL,
                department TEXT NOT NULL,
                budget_amount REAL NOT NULL
            );
            CREATE INDEX idx_transactions_date ON transactions(transaction_date);
            CREATE INDEX idx_transactions_department ON transactions(department);
            CREATE INDEX idx_transactions_status ON transactions(status);
        """)
        departments = ["Engineering", "Sales", "Marketing", "Operations", "People"]
        categories = ["Payroll", "Software", "Travel", "Marketing", "Infrastructure", "Training"]
        methods = ["Bank Transfer", "Corporate Card", "Purchase Order"]
        rows = []
        for transaction_id in range(1, 3001):
            day = BASE_DATE - timedelta(days=rng.randint(0, 364))
            rows.append((
                transaction_id, day.isoformat(), rng.choice(departments),
                rng.choice(categories), round(rng.uniform(250, 85000), 2),
                rng.choices(["approved", "pending", "rejected"], weights=[82, 12, 6])[0],
                rng.choice(methods), f"CC-{rng.randint(100, 125)}",
            ))
        connection.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
        budgets = []
        budget_id = 1
        for month_offset in range(12):
            month_date = date(BASE_DATE.year, BASE_DATE.month, 1) - timedelta(days=month_offset * 30)
            month = month_date.strftime("%Y-%m")
            for department in departments:
                budgets.append((budget_id, month, department, round(rng.uniform(150000, 900000), 2)))
                budget_id += 1
        connection.executemany("INSERT INTO department_budgets VALUES (?, ?, ?, ?)", budgets)
        connection.commit()
        return {"transactions": len(rows), "department_budgets": len(budgets)}
    finally:
        connection.close()


def build_customer_ops() -> dict[str, int]:
    rng = random.Random(20261201)
    path = OUTPUT_DIR / "customer_ops.db"
    connection = connect(path)
    try:
        connection.executescript("""
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                segment TEXT NOT NULL,
                region TEXT NOT NULL,
                signup_date TEXT NOT NULL,
                lifetime_value REAL NOT NULL
            );
            CREATE TABLE support_tickets (
                ticket_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                resolution_hours REAL,
                satisfaction_score INTEGER,
                FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
            );
            CREATE INDEX idx_tickets_customer ON support_tickets(customer_id);
            CREATE INDEX idx_tickets_created ON support_tickets(created_at);
            CREATE INDEX idx_tickets_status ON support_tickets(status);
        """)
        segments = ["Consumer", "Small Business", "Enterprise"]
        regions = ["North", "South", "East", "West", "Central"]
        customers = []
        for customer_id in range(1, 801):
            signup = BASE_DATE - timedelta(days=rng.randint(30, 1500))
            customers.append((
                customer_id, rng.choice(segments), rng.choice(regions),
                signup.isoformat(), round(rng.uniform(100, 25000), 2),
            ))
        connection.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?)", customers)
        categories = ["Billing", "Delivery", "Account", "Product", "Technical"]
        tickets = []
        for ticket_id in range(1, 2201):
            created = BASE_DATE - timedelta(days=rng.randint(0, 365))
            status = rng.choices(["open", "in_progress", "resolved"], weights=[12, 18, 70])[0]
            resolution = round(rng.uniform(0.5, 96), 1) if status == "resolved" else None
            satisfaction = rng.randint(1, 5) if status == "resolved" else None
            tickets.append((
                ticket_id, rng.randint(1, 800), created.isoformat(),
                rng.choice(categories), rng.choice(["low", "medium", "high", "urgent"]),
                status, resolution, satisfaction,
            ))
        connection.executemany("INSERT INTO support_tickets VALUES (?, ?, ?, ?, ?, ?, ?, ?)", tickets)
        connection.commit()
        return {"customers": len(customers), "support_tickets": len(tickets)}
    finally:
        connection.close()


def main() -> None:
    for domain, counts in (("HR", build_hr()), ("finance", build_finance()), ("customer operations", build_customer_ops())):
        print(f"Created synthetic {domain} dataset:")
        for table, count in counts.items():
            print(f"  {table}: {count:,} rows")


if __name__ == "__main__":
    main()
