const express = require("express");
const chatRouter = require("./routes/chatRoutes");
const healthRouter = require("./routes/healthRoutes");

const app = express();

app.use(express.json());

app.use("/api/chat", chatRouter);
app.use("/api/health", healthRouter);

module.exports = app;
