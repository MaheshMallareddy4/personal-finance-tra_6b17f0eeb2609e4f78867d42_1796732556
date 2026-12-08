"""Parameterized SQL repository with explicit short-lived transactions."""
from contextlib import contextmanager
from datetime import date
from pathlib import Path
import sqlite3

from .domain import Expense, Income, Ledger, Transaction, money


class Database:
    def __init__(self, path: str):
        self.path = path

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(Path(__file__).with_name("schema.sql").read_text())


def serialize(row) -> dict:
    return {"id": row["id"], "category_id": row["category_id"], "kind": row["kind"],
            "amount": money(row["amount_cents"]), "occurred_on": row["occurred_on"],
            "description": row["description"]}


class TransactionRepository:
    def __init__(self, database: Database):
        self.database = database

    def get(self, user_id: int, transaction_id: int):
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM transactions WHERE user_id=? AND id=?",
                                     (user_id, transaction_id)).fetchone()
            return serialize(row) if row else None

    def save(self, user_id: int, item: Transaction, transaction_id: int | None = None):
        values = (item.category_id, item.kind, item.amount_cents,
                  item.occurred_on.isoformat(), item.description)
        with self.database.connect() as connection:
            if transaction_id is None:
                cursor = connection.execute(
                    "INSERT INTO transactions(category_id,kind,amount_cents,occurred_on,description,user_id) "
                    "VALUES(?,?,?,?,?,?)", (*values, user_id))
                transaction_id = cursor.lastrowid
            else:
                cursor = connection.execute(
                    "UPDATE transactions SET category_id=?,kind=?,amount_cents=?,occurred_on=?,description=? "
                    "WHERE user_id=? AND id=?", (*values, user_id, transaction_id))
                if cursor.rowcount == 0:
                    return None
            row = connection.execute("SELECT * FROM transactions WHERE user_id=? AND id=?",
                                     (user_id, transaction_id)).fetchone()
            return serialize(row)

    def delete(self, user_id: int, transaction_id: int) -> bool:
        with self.database.connect() as connection:
            return connection.execute("DELETE FROM transactions WHERE user_id=? AND id=?",
                                      (user_id, transaction_id)).rowcount > 0

    @staticmethod
    def filters(user_id, start=None, end=None, category_id=None, kind=None):
        clauses, params = ["user_id=?"], [user_id]
        for column, operator, value in (("occurred_on", ">=", start), ("occurred_on", "<=", end),
                                        ("category_id", "=", category_id), ("kind", "=", kind)):
            if value is not None:
                clauses.append(f"{column}{operator}?")  # identifiers are internal constants
                params.append(value.isoformat() if isinstance(value, date) else value)
        return " AND ".join(clauses), params

    def list(self, user_id, *, limit=50, offset=0, **filters):
        where, params = self.filters(user_id, **filters)
        with self.database.connect() as connection:
            rows = connection.execute(f"SELECT * FROM transactions WHERE {where} "
                                      "ORDER BY occurred_on DESC,id DESC LIMIT ? OFFSET ?",
                                      (*params, limit, offset)).fetchall()
            return [serialize(row) for row in rows]

    def report(self, user_id, **filters):
        where, params = self.filters(user_id, **filters)
        with self.database.connect() as connection:
            rows = connection.execute(f"SELECT * FROM transactions WHERE {where}", params)
            items = ((Income if row["kind"] == "income" else Expense)(
                row["amount_cents"], row["category_id"], date.fromisoformat(row["occurred_on"]),
                row["description"]) for row in rows)
            return Ledger().summarize(items)
