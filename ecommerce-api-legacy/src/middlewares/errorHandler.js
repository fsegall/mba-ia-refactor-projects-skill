function errorHandler(err, req, res, next) {
    console.error('[ERROR]', err);
    res.status(500).json({ erro: 'Erro interno' });
}

module.exports = { errorHandler };
