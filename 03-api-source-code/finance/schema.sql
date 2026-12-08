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
