const { dbGet, dbAll } = require('../database');

function findActiveById(id) {
    return dbGet('SELECT * FROM courses WHERE id = ? AND active = 1', [id]);
}

function findAll() {
    return dbAll('SELECT * FROM courses');
}

module.exports = { findActiveById, findAll };
