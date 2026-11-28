const express = require('express');
const settings = require('./config/settings');
const { registerRoutes } = require('./routes/routes');
const { errorHandler } = require('./middlewares/errorHandler');

const app = express();
app.use(express.json());

registerRoutes(app);
app.use(errorHandler);

app.listen(settings.port, () => {
    console.log(`API de cursos rodando na porta ${settings.port}...`);
});

module.exports = app;
