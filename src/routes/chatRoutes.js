const express = require("express");
const chatService = require("../services/chat/chatService");

const router = express.Router();

router.post("/", async (req, res, next) => {
  try {
    const { question } = req.body || {};

    if (!question || !String(question).trim()) {
      return res.status(400).json({
        ok: false,
        error: "question is required",
      });
    }

    const result = await chatService.answerQuestion(question);

    return res.json({
      ok: true,
      data: result,
    });
  } catch (error) {
    return next(error);
  }
});

module.exports = router;
