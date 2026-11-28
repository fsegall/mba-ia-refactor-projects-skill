const checkoutController = require('../controllers/checkoutController');
const reportController = require('../controllers/reportController');
const userController = require('../controllers/userController');
const { requireAdminKey } = require('../middlewares/auth');
const { asyncHandler } = require('../middlewares/asyncHandler');

function registerRoutes(app) {
    app.post('/api/checkout', asyncHandler(checkoutController.checkout));
    app.get('/api/admin/financial-report', requireAdminKey, asyncHandler(reportController.financialReport));
    app.delete('/api/users/:id', requireAdminKey, asyncHandler(userController.deleteUser));
}

module.exports = { registerRoutes };
