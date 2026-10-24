-- MVP schema. CREATE IF NOT EXISTS preserves existing records.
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

CREATE TABLE IF NOT EXISTS assignments (
 id INTEGER PRIMARY KEY, dealer_id INTEGER NOT NULL REFERENCES dealers(id),
 table_id INTEGER NOT NULL REFERENCES gaming_tables(id),
 start_at TEXT NOT NULL, end_at TEXT NOT NULL CHECK(end_at > start_at)
);
CREATE TABLE IF NOT EXISTS breaks (
 id INTEGER PRIMARY KEY, dealer_id INTEGER NOT NULL REFERENCES dealers(id),
 start_at TEXT NOT NULL, end_at TEXT NOT NULL CHECK(end_at > start_at)
);
CREATE INDEX IF NOT EXISTS assignment_dealer_time ON assignments(dealer_id,start_at,end_at);
CREATE INDEX IF NOT EXISTS assignment_table_time ON assignments(table_id,start_at,end_at);
CREATE INDEX IF NOT EXISTS break_dealer_time ON breaks(dealer_id,start_at,end_at);
CREATE TABLE IF NOT EXISTS audit_events (
 id INTEGER PRIMARY KEY, actor TEXT NOT NULL, occurred_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 action TEXT NOT NULL, entity TEXT NOT NULL, record_id TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS audit_dealers_insert AFTER INSERT ON dealers BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'INSERT','dealers',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_dealers_update AFTER UPDATE ON dealers BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'UPDATE','dealers',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_dealers_delete AFTER DELETE ON dealers BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'DELETE','dealers',OLD.id); END;
CREATE TRIGGER IF NOT EXISTS audit_gaming_tables_insert AFTER INSERT ON gaming_tables BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'INSERT','gaming_tables',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_gaming_tables_update AFTER UPDATE ON gaming_tables BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'UPDATE','gaming_tables',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_gaming_tables_delete AFTER DELETE ON gaming_tables BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'DELETE','gaming_tables',OLD.id); END;
CREATE TRIGGER IF NOT EXISTS audit_qualifications_insert AFTER INSERT ON qualifications BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'INSERT','qualifications',NEW.dealer_id || ':' || NEW.game_id); END;
CREATE TRIGGER IF NOT EXISTS audit_qualifications_update AFTER UPDATE ON qualifications BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'UPDATE','qualifications',NEW.dealer_id || ':' || NEW.game_id); END;
CREATE TRIGGER IF NOT EXISTS audit_qualifications_delete AFTER DELETE ON qualifications BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'DELETE','qualifications',OLD.dealer_id || ':' || OLD.game_id); END;
CREATE TRIGGER IF NOT EXISTS audit_shifts_insert AFTER INSERT ON shifts BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'INSERT','shifts',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_shifts_update AFTER UPDATE ON shifts BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'UPDATE','shifts',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_shifts_delete AFTER DELETE ON shifts BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'DELETE','shifts',OLD.id); END;
CREATE TRIGGER IF NOT EXISTS audit_assignments_insert AFTER INSERT ON assignments BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'INSERT','assignments',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_assignments_update AFTER UPDATE ON assignments BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'UPDATE','assignments',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_assignments_delete AFTER DELETE ON assignments BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'DELETE','assignments',OLD.id); END;
CREATE TRIGGER IF NOT EXISTS audit_breaks_insert AFTER INSERT ON breaks BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'INSERT','breaks',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_breaks_update AFTER UPDATE ON breaks BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'UPDATE','breaks',NEW.id); END;
CREATE TRIGGER IF NOT EXISTS audit_breaks_delete AFTER DELETE ON breaks BEGIN INSERT INTO audit_events(actor,action,entity,record_id) VALUES(current_actor(),'DELETE','breaks',OLD.id); END;
