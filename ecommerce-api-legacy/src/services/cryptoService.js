const bcrypt = require('bcryptjs');

// Substitui badCrypto() (base64 repetido, não era hash real nenhum) por bcrypt,
// que tem salt embutido e fator de custo configurável.
function hashPassword(plainText) {
    return bcrypt.hashSync(plainText, 10);
}

function comparePassword(plainText, hash) {
    return bcrypt.compareSync(plainText, hash);
}

module.exports = { hashPassword, comparePassword };
