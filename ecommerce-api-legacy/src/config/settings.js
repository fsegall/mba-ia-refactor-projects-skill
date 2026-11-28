require('dotenv').config();

function requireEnv(name) {
    const value = process.env[name];
    if (!value) {
        throw new Error(`Variável de ambiente obrigatória ausente: ${name}`);
    }
    return value;
}

module.exports = {
    port: process.env.PORT || 3000,
    adminApiKey: requireEnv('ADMIN_API_KEY'),
};
