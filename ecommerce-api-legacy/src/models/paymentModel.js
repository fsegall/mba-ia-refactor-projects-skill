const { dbRun } = require('../database');

function create(enrollmentId, amount, status) {
    return dbRun('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enrollmentId, amount, status]);
}

function deleteByEnrollmentId(enrollmentId) {
    return dbRun('DELETE FROM payments WHERE enrollment_id = ?', [enrollmentId]);
}

module.exports = { create, deleteByEnrollmentId };
