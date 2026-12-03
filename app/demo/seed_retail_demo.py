"""Create a deterministic synthetic retail analytics database for QueryMind demos.

Usage:
    python app/demo/seed_retail_demo.py
    python app/demo/seed_retail_demo.py --output app/demo/retail_analytics.db

The target database is rebuilt on each run. All records are synthetic.
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path


BASE_DATE = date(2026, 12, 3)
REGIONS = ("North", "South", "East", "West", "Central")
SEGMENTS = ("Consumer", "Small Business", "Enterprise")
CHANNELS = ("Web", "Mobile", "Store", "Partner")
CATEGORIES = ("Electronics", "Home", "Office", "Outdoor", "Accessories")


def build_database(output: Path) -> dict[str, int]:
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2030)

    connection = sqlite3.connect(output)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(
            """
            DROP TABLE IF EXISTS support_tickets;
            DROP TABLE IF EXISTS web_sessions;
            DROP TABLE IF EXISTS order_items;
            DROP TABLE IF EXISTS orders;
            DROP TABLE IF EXISTS products;
            DROP TABLE IF EXISTS customers;

            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                customer_name TEXT NOT NULL,
                region TEXT NOT NULL,
                segment TEXT NOT NULL,
                signup_date TEXT NOT NULL
            );
            CREATE TABLE products (
                product_id INTEGER PRIMARY KEY,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit_price REAL NOT NULL CHECK (unit_price >= 0),
                unit_cost REAL NOT NULL CHECK (unit_cost >= 0)
            );
            CREATE TABLE orders (
                order_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
                order_date TEXT NOT NULL,
                status TEXT NOT NULL,
                channel TEXT NOT NULL
            );
            CREATE TABLE order_items (
                order_item_id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL REFERENCES orders(order_id),
                product_id INTEGER NOT NULL REFERENCES products(product_id),
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                unit_price REAL NOT NULL,
                discount_pct REAL NOT NULL CHECK (discount_pct BETWEEN 0 AND 0.8)
            );
            CREATE TABLE support_tickets (
                ticket_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
                created_date TEXT NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL,
                satisfaction_score INTEGER CHECK (
                    satisfaction_score BETWEEN 1 AND 5
                )
            );
            CREATE TABLE web_sessions (
                session_id INTEGER PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(customer_id),
                session_date TEXT NOT NULL,
                channel TEXT NOT NULL,
                device TEXT NOT NULL,
                converted INTEGER NOT NULL CHECK (converted IN (0, 1))
            );

            CREATE INDEX idx_orders_customer_date
                ON orders(customer_id, order_date);
            CREATE INDEX idx_orders_date_status
                ON orders(order_date, status);
            CREATE INDEX idx_order_items_order
                ON order_items(order_id);
            CREATE INDEX idx_order_items_product
                ON order_items(product_id);
            CREATE INDEX idx_tickets_customer_date
                ON support_tickets(customer_id, created_date);
            CREATE INDEX idx_sessions_date_channel
                ON web_sessions(session_date, channel);
            """
        )

        customers = []
        for customer_id in range(1, 601):
            signup = BASE_DATE - timedelta(days=rng.randint(30, 900))
            customers.append((
                customer_id,
                f"Demo Customer {customer_id:04d}",
                rng.choice(REGIONS),
                rng.choice(SEGMENTS),
                signup.isoformat(),
            ))
        connection.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?)", customers
        )

        products = []
        for product_id in range(1, 61):
            category = CATEGORIES[(product_id - 1) % len(CATEGORIES)]
            cost = round(rng.uniform(8, 650), 2)
            price = round(cost * rng.uniform(1.2, 2.1), 2)
            products.append((
                product_id,
                f"{category} Product {product_id:03d}",
                category,
                price,
                cost,
            ))
        connection.executemany(
            "INSERT INTO products VALUES (?, ?, ?, ?, ?)", products
        )

        orders = []
        items = []
        for order_id in range(1, 5001):
            customer_id = rng.randint(1, 600)
            days_ago = rng.randint(0, 700)
            order_date = BASE_DATE - timedelta(days=days_ago)
            status = rng.choices(
                ("completed", "shipped", "processing", "cancelled", "returned"),
                weights=(72, 10, 8, 6, 4),
                k=1,
            )[0]
            orders.append((
                order_id,
                customer_id,
                order_date.isoformat(),
                status,
                rng.choice(CHANNELS),
            ))
            for _ in range(rng.randint(1, 4)):
                product = rng.choice(products)
                items.append((
                    len(items) + 1,
                    order_id,
                    product[0],
                    rng.randint(1, 5),
                    product[3],
                    round(rng.choice((0, 0, 0.05, 0.10, 0.15, 0.20)), 2),
                ))

        connection.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?)", orders
        )
        connection.executemany(
            "INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?)", items
        )

        tickets = []
        ticket_categories = ("Delivery", "Product Quality", "Billing", "Returns", "Account")
        for ticket_id in range(1, 901):
            tickets.append((
                ticket_id,
                rng.randint(1, 600),
                (BASE_DATE - timedelta(days=rng.randint(0, 700))).isoformat(),
                rng.choice(ticket_categories),
                rng.choice(("open", "in_progress", "resolved")),
                rng.choice((None, 1, 2, 3, 4, 5)),
            ))
        connection.executemany(
            "INSERT INTO support_tickets VALUES (?, ?, ?, ?, ?, ?)", tickets
        )

        sessions = []
        for session_id in range(1, 8001):
            sessions.append((
                session_id,
                rng.choice((None, *range(1, 601))),
                (BASE_DATE - timedelta(days=rng.randint(0, 365))).isoformat(),
                rng.choice(CHANNELS),
                rng.choice(("desktop", "mobile", "tablet")),
                rng.choices((0, 1), weights=(78, 22), k=1)[0],
            ))
        connection.executemany(
            "INSERT INTO web_sessions VALUES (?, ?, ?, ?, ?, ?)", sessions
        )
        connection.commit()

        return {
            "customers": len(customers),
            "products": len(products),
            "orders": len(orders),
            "order_items": len(items),
            "support_tickets": len(tickets),
            "web_sessions": len(sessions),
        }
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "retail_analytics.db",
        help="Output SQLite database path (the target is rebuilt).",
    )
    args = parser.parse_args()
    counts = build_database(args.output)
    print(f"Created synthetic retail analytics database: {args.output.resolve()}")
    for table, count in counts.items():
        print(f"{table}: {count:,} rows")


if __name__ == "__main__":
    main()
