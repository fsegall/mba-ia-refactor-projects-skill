// Express 4 não propaga rejeição de Promise de um handler async para o
// errorHandler automaticamente — este wrapper garante que qualquer erro
// caia no middleware de erro centralizado, em vez de virar unhandled rejection.
function asyncHandler(fn) {
    return (req, res, next) => fn(req, res, next).catch(next);
}

module.exports = { asyncHandler };
