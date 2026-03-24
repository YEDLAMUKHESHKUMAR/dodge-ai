const queryService = require("../queries/queryService");

function normalizeQuestion(question) {
  return String(question || "").trim().toLowerCase();
}

function extractBillingDocumentId(question) {
  const match = String(question || "").match(/\b\d{6,}\b/);
  return match ? match[0] : null;
}

function classifyIntent(question) {
  const normalizedQuestion = normalizeQuestion(question);

  if (
    normalizedQuestion.includes("delivered") &&
    normalizedQuestion.includes("not billed")
  ) {
    return {
      intent: "findDeliveredNotBilled",
      params: {},
    };
  }

  if (
    normalizedQuestion.includes("billed") &&
    (
      normalizedQuestion.includes("not cleared") ||
      normalizedQuestion.includes("not paid") ||
      normalizedQuestion.includes("open receivable")
    )
  ) {
    return {
      intent: "findBilledNotCleared",
      params: {},
    };
  }

  if (
    normalizedQuestion.includes("clearing status") ||
    normalizedQuestion.includes("payment status") ||
    normalizedQuestion.includes("status of billing") ||
    normalizedQuestion.includes("status for billing")
  ) {
    return {
      intent: "getClearingStatus",
      params: {
        billingDocumentId: extractBillingDocumentId(question),
      },
    };
  }

  return {
    intent: "unknown",
    params: {},
  };
}

async function runIntent(intentResult) {
  switch (intentResult.intent) {
    case "findDeliveredNotBilled": {
      const results = await queryService.findDeliveredNotBilled();

      return {
        intent: intentResult.intent,
        answer: `Found ${results.length} delivered but not billed delivery items.`,
        data: {
          count: results.length,
          results,
        },
      };
    }

    case "findBilledNotCleared": {
      const results = await queryService.findBilledNotCleared();

      return {
        intent: intentResult.intent,
        answer: `Found ${results.length} billed but not cleared delivery items.`,
        data: {
          count: results.length,
          results,
        },
      };
    }

    case "getClearingStatus": {
      const { billingDocumentId } = intentResult.params;

      if (!billingDocumentId) {
        return {
          intent: intentResult.intent,
          answer: "I could not find a billing document ID in the question.",
          data: {
            billingDocumentId: null,
            result: null,
          },
        };
      }

      const result = await queryService.getClearingStatus(billingDocumentId);

      return {
        intent: intentResult.intent,
        answer: `Billing document ${billingDocumentId} has status: ${result.status}.`,
        data: {
          billingDocumentId,
          result,
        },
      };
    }

    default:
      return {
        intent: "unknown",
        answer:
          "I could not map that question to a supported query yet. Try asking about delivered but not billed items, billed but not cleared items, or clearing status for a billing document.",
        data: null,
      };
  }
}

async function answerQuestion(question) {
  const intentResult = classifyIntent(question);
  const executionResult = await runIntent(intentResult);

  return {
    question,
    intent: executionResult.intent,
    answer: executionResult.answer,
    data: executionResult.data,
  };
}

module.exports = {
  classifyIntent,
  answerQuestion,
};
