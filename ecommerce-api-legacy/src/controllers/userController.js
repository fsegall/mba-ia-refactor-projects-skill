const { dbRun } = require('../database');
const userModel = require('../models/userModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');

// Antes: deletava o usuário e devolvia na própria resposta que matrículas e
// pagamentos "ficaram sujos no banco". Agora: limpa os relacionados antes,
// dentro de uma transação, e exige autenticação de admin (rota protegida).
async function deleteUser(req, res) {
    const userId = req.params.id;

    try {
        const enrollments = await enrollmentModel.findByUserId(userId);

        await dbRun('BEGIN TRANSACTION');
        for (const enrollment of enrollments) {
            await paymentModel.deleteByEnrollmentId(enrollment.id);
        }
        await enrollmentModel.deleteByUserId(userId);
        await userModel.deleteById(userId);
        await dbRun('COMMIT');

        return res.json({ msg: 'Usuário e dados relacionados removidos com sucesso' });
    } catch (err) {
        await dbRun('ROLLBACK');
        return res.status(500).send('Erro ao remover usuário');
    }
}

module.exports = { deleteUser };
