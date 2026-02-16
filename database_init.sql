CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    login TEXT UNIQUE,
    password_hash TEXT,
    name TEXT,
    surname TEXT,
    role TEXT,
    wallet_balance REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS horses (
    horse_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    breed TEXT,
    sex TEXT,
    weight REAL,
    color TEXT,
    birth_date TEXT,
    is_in_auction BOOLEAN DEFAULT 0,
    owner_id INTEGER,
    FOREIGN KEY(owner_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS auctions (
    auction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    horse_id INTEGER,
    start_date TEXT,
    end_date TEXT,
    min_price REAL,
    min_bid_increment REAL,
    current_price REAL,
    winner_id INTEGER NULL,
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY(horse_id) REFERENCES horses(horse_id),
    FOREIGN KEY(winner_id) REFERENCES users(user_id)
);

-- Prosty moduł wiadomości klient <-> kierownik
CREATE TABLE IF NOT EXISTS messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL,
    receiver_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    content TEXT NOT NULL,
    is_read INTEGER DEFAULT 0,
    FOREIGN KEY(sender_id) REFERENCES users(user_id),
    FOREIGN KEY(receiver_id) REFERENCES users(user_id)
);

-- Dane demo
INSERT INTO users (login, password_hash, name, surname, role, wallet_balance)
VALUES ('kierownik', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'Jan', 'Kowalski', 'manager', 0);

INSERT INTO users (login, password_hash, name, surname, role, wallet_balance)
VALUES ('klient', 'e606e38b0d8c19b24cf0ee3808183162ea7cd63ff7912dbb22b5e803286b4446', 'Anna', 'Nowak', 'client', 50000);

INSERT INTO horses (name, breed, sex, weight, color, birth_date, owner_id)
VALUES ('Błyskawica', 'Arabski', 'Klacz', 450, 'Siwy', '2019-05-12', 1);

INSERT INTO horses (name, breed, sex, weight, color, birth_date, owner_id)
VALUES ('Grom', 'Angielski', 'Ogier', 520, 'Gniady', '2020-03-01', 1);
