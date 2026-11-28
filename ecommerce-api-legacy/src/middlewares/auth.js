const { adminApiKey } = require('../config/settings');

// Antes: DELETE /api/users/:id não checava identidade nenhuma.
function requireAdminKey(req, res, next) {
    if (req.headers['x-admin-key'] !== adminApiKey) {
        return res.status(403).json({ erro: 'Acesso administrativo negado' });
    }
    next();
}

module.exports = { requireAdminKey };
