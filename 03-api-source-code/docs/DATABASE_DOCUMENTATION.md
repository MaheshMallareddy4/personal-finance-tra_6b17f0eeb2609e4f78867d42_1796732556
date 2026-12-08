# Database documentation

## ER diagram

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : authenticates
    USERS ||--o{ CATEGORIES : owns
    USERS ||--o{ TRANSACTIONS : records
    CATEGORIES ||--o{ TRANSACTIONS : classifies
    USERS {
        integer id PK
        text username UK
        text password_hash
        text currency
    }
    SESSIONS {
        text token_hash PK
        integer user_id FK
        integer expires_at
    }
    CATEGORIES {
        integer id PK
        integer user_id FK
        text name
    }
    TRANSACTIONS {
        integer id PK
        integer user_id FK
        integer category_id FK
        text kind
        integer amount_cents
        text occurred_on
        text description
    }
```

Plain-text relationship view for renderers without Mermaid:

```text
users (1) ---- (0..many) sessions
users (1) ---- (0..many) categories
users (1) ---- (0..many) transactions
categories (1) ---- (0..many) transactions
transaction(user_id, category_id) -> category(user_id, id)
```

Every session, category and transaction belongs to exactly one user. Every
transaction belongs to exactly one category owned by that same user. Categories
and users may exist with no transactions. A session references only its owner.

## Data dictionary and integrity

| Table | Key and constraints | Purpose |
|---|---|---|
| users | integer PK; case-insensitive unique username (3-40); NOT NULL password_hash and three-character currency | account identity and a single currency label |
| sessions | token_hash PK; user FK; expiry in Unix seconds | one-hour revocable bearer sessions; raw tokens never stored |
| categories | integer PK; user FK; case-insensitive unique (user_id,name); unique (user_id,id) | per-user classification; trimmed names, 1-60 characters |
| transactions | integer PK; user FK; composite category ownership FK; positive integer amount; kind/date/description checks | financial records in exact minor units |

Users and categories are separate entities rather than names repeated in each
transaction. Category labels are not duplicated in transaction rows; user currency
is stored once per account. `user_id` on transactions is an intentional ownership
key used in both filtering and the composite foreign key. Independent tests verify
that SQL rejects another user's category even when the API is bypassed.

Transactions store only positive amounts and an income/expense kind. The app
applies the sign. Amounts support 0.01 through 9,999,999,999.99 with two decimal
places; SQL stores 1 through 999,999,999,999 minor units. Dates use YYYY-MM-DD
without timezones. The date CHECK rejects nonexistent dates. No exchange rates
or currencies with different minor-unit precision are modeled.

Foreign keys are enabled on every connection. Category deletion is restricted
while referenced; users/sessions have cascade ownership references, though no
user-delete endpoint is exposed. Passwords are salted scrypt hashes; only SHA-256
digests of random 256-bit bearer tokens are persisted. Do not store plaintext
passwords or tokens in exports, repositories or evaluation attachments.

## SQL schema (the exact file used at startup)

```sql
-- Schema v1. Each connection MUST enable foreign_keys.
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE
        CHECK(length(username) BETWEEN 3 AND 40),
    password_hash TEXT NOT NULL,
    currency TEXT NOT NULL CHECK(length(currency) = 3)
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at);
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL COLLATE NOCASE CHECK(length(trim(name)) BETWEEN 1 AND 60),
    UNIQUE(user_id, name),
    UNIQUE(user_id, id)
);
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK(kind IN ('income', 'expense')),
    amount_cents INTEGER NOT NULL
        CHECK(typeof(amount_cents) = 'integer' AND amount_cents BETWEEN 1 AND 999999999999),
    occurred_on TEXT NOT NULL CHECK(
        length(occurred_on) = 10 AND
        COALESCE(date(occurred_on, '+0 days') = occurred_on, 0)
    ),
    description TEXT NOT NULL DEFAULT '' CHECK(length(description) <= 500),
    FOREIGN KEY(user_id, category_id) REFERENCES categories(user_id, id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_tx_user_date ON transactions(user_id, occurred_on DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_tx_user_category_date ON transactions(user_id, category_id, occurred_on DESC);
```

## Query behavior and transaction boundaries

All values are passed through SQLite placeholders. The only dynamic SQL fragments
are internal allowlisted filter clauses. Financial record reads and writes are
scoped to the authenticated user_id.
Writes run inside explicit connection transactions, roll back on exceptions, and
close their connection. WAL plus a 10-second busy timeout supports modest local
concurrency; SQLite serializes writers. There is no shared connection across threads.

The date index supports user/date filtering and stable date+ID pagination; the
category index helps user/category/date queries. Deep OFFSET scans cost additional
work. The report streams all matching rows to a one-pass dictionary aggregation
(O(n) time, O(k) category storage). Very large datasets would benefit from dedicated
SQL aggregates or precomputed summaries; the current design demonstrates the
required Python data structures without materializing the full transaction list.

Example parameterized read:

```sql
SELECT * FROM transactions
WHERE user_id = ? AND occurred_on >= ? AND occurred_on <= ?
ORDER BY occurred_on DESC, id DESC LIMIT ? OFFSET ?;
```

Initialization is idempotent schema v1 creation, not a migration system. Use a
durable disk and one service instance for deployment; retain backups. See the
deployment guide for WAL-safe backups and future schema changes.
