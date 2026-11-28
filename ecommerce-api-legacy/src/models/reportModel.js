const { dbAll } = require('../database');

// Antes: 1 query de courses + 1 de enrollments por curso + 2 de user/payment por matrícula
// (3 níveis de callback aninhado). Agora: 1 query com JOIN, agrupada em memória.
async function financialReport() {
    const rows = await dbAll(`
        SELECT
            c.id AS course_id, c.title AS course_title,
            u.name AS student_name,
            p.amount AS payment_amount, p.status AS payment_status
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN users u ON u.id = e.user_id
        LEFT JOIN payments p ON p.enrollment_id = e.id
    `);

    const courses = new Map();
    for (const row of rows) {
        if (!courses.has(row.course_id)) {
            courses.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
        }
        const courseData = courses.get(row.course_id);
        if (row.student_name) {
            if (row.payment_status === 'PAID') {
                courseData.revenue += row.payment_amount;
            }
            courseData.students.push({ student: row.student_name, paid: row.payment_amount || 0 });
        }
    }

    return Array.from(courses.values());
}

module.exports = { financialReport };
