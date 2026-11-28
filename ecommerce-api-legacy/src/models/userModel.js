const { dbGet, dbRun } = require('../database');

function findByEmail(email) {
    return dbGet('SELECT * FROM users WHERE email = ?', [email]);
}

function create(name, email, passwordHash) {
    return dbRun('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
}

function deleteById(id) {
    return dbRun('DELETE FROM users WHERE id = ?', [id]);
}

module.exports = { findByEmail, create, deleteById };
