DROP TABLE IF EXISTS messages;
DROP TABLE IF EXISTS meetups;
DROP TABLE IF EXISTS blocks;
DROP TABLE IF EXISTS dogs;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    username TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP    
);

CREATE TABLE dogs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    age INTEGER NOT NULL,
    sex TEXT NOT NULL CHECK (sex in ('Male', 'Female')),
    zip_code TEXT NOT NULL,
    size INTEGER NOT NULL CHECK (size BETWEEN 1 AND 5),
    energy_level INTEGER NOT NULL CHECK (energy_level BETWEEN 1 AND 5),
    temperament INTEGER NOT NULL CHECK (temperament BETWEEN 1 AND 5),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users (id)
);

CREATE TABLE blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    blocker_id INTEGER NOT NULL,
    blocked_id INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (blocker_id, blocked_id),
    CHECK (blocker_id != blocked_id),
    FOREIGN KEY (blocker_id) REFERENCES users (id),
    FOREIGN KEY (blocked_id) REFERENCES users (id)
);

CREATE TABLE meetups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    requester_id INTEGER NOT NULL,
    recipient_id INTEGER NOT NULL,
    requester_dog_id INTEGER NOT NULL,
    recipient_dog_id INTEGER NOT NULL,
    park TEXT NOT NULL,
    meet_at TEXT NOT NULL,  -- local time, 'YYYY-MM-DD HH:MM'
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'declined')),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (requester_id != recipient_id),
    FOREIGN KEY (requester_id) REFERENCES users (id),
    FOREIGN KEY (recipient_id) REFERENCES users (id),
    FOREIGN KEY (requester_dog_id) REFERENCES dogs (id),
    FOREIGN KEY (recipient_dog_id) REFERENCES dogs (id)
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id INTEGER NOT NULL,
    recipient_id INTEGER NOT NULL,
    body TEXT NOT NULL CHECK (length(trim(body)) > 0),
    sent_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,  -- UTC
    CHECK (sender_id != recipient_id),
    FOREIGN KEY (sender_id) REFERENCES users (id),
    FOREIGN KEY (recipient_id) REFERENCES users (id)
);
