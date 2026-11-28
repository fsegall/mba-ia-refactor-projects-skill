const { dbRun } = require('../database');
const courseModel = require('../models/courseModel');
const userModel = require('../models/userModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const auditLogModel = require('../models/auditLogModel');
const cryptoService = require('../services/cryptoService');

async function checkout(req, res) {
    const usuario = req.body.usr;
    const email = req.body.eml;
    const senha = req.body.pwd;
    const cursoId = req.body.c_id;
    const numeroCartao = req.body.card;

    if (!usuario || !email || !cursoId || !numeroCartao) {
        return res.status(400).send('Bad Request');
    }

    const curso = await courseModel.findActiveById(cursoId);
    if (!curso) {
        return res.status(404).send('Curso não encontrado');
    }

    let user = await userModel.findByEmail(email);
    let userId;
    if (!user) {
        const hash = cryptoService.hashPassword(senha || '123456');
        const result = await userModel.create(usuario, email, hash);
        userId = result.lastID;
    } else {
        userId = user.id;
    }

    // Nunca logar o número do cartão — antes era impresso em texto puro no console.
    const status = numeroCartao.startsWith('4') ? 'PAID' : 'DENIED';
    if (status === 'DENIED') {
        return res.status(400).send('Pagamento recusado');
    }

    try {
        await dbRun('BEGIN TRANSACTION');
        const enrollment = await enrollmentModel.create(userId, cursoId);
        await paymentModel.create(enrollment.lastID, curso.price, status);
        await auditLogModel.create(`Checkout curso ${cursoId} por ${userId}`);
        await dbRun('COMMIT');

        return res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollment.lastID });
    } catch (err) {
        await dbRun('ROLLBACK');
        return res.status(500).send('Erro ao processar checkout');
    }
}

module.exports = { checkout };
