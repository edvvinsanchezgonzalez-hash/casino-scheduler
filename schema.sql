-- Initial implementation: scheduling assignments and breaks are future work.
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
 token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
 last_seen REAL NOT NULL, csrf TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dealers (
 id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
 active INTEGER NOT NULL CHECK(active IN (0,1))
);
CREATE TABLE IF NOT EXISTS games (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS gaming_tables (
 id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, game_id INTEGER NOT NULL REFERENCES games(id),
 status TEXT NOT NULL CHECK(status IN ('open','closed'))
);
CREATE TABLE IF NOT EXISTS qualifications (
 dealer_id INTEGER REFERENCES dealers(id) NOT NULL,
 game_id INTEGER REFERENCES games(id) NOT NULL, PRIMARY KEY(dealer_id,game_id)
);
CREATE TABLE IF NOT EXISTS shifts (
 id INTEGER PRIMARY KEY, dealer_id INTEGER NOT NULL REFERENCES dealers(id),
 start_at TEXT NOT NULL, end_at TEXT NOT NULL CHECK(end_at > start_at)
);
CREATE INDEX IF NOT EXISTS shift_dealer_time ON shifts(dealer_id,start_at,end_at);
