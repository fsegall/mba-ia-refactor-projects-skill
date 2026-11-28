const { dbAll, dbRun } = require('../database');

function create(userId, courseId) {
    return dbRun('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
}

function findByUserId(userId) {
    return dbAll('SELECT * FROM enrollments WHERE user_id = ?', [userId]);
}

function deleteByUserId(userId) {
    return dbRun('DELETE FROM enrollments WHERE user_id = ?', [userId]);
}

module.exports = { create, findByUserId, deleteByUserId };
