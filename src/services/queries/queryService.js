const entityModelService = require("../models/entityModelService");
const processStateService = require("../processState/processStateService");
const relationshipService = require("../relationships/relationshipService");

function indexById(records) {
  return Object.fromEntries(records.map((record) => [record.id, record]));
}

async function buildQueryContext() {
  const [entities, relationships, processStates] = await Promise.all([
    entityModelService.loadCanonicalEntities(),
    relationshipService.loadRelationships(),
    processStateService.loadProcessStates(),
  ]);

  return {
    entities,
    relationships,
    processStates,
    indexes: {
      billingDocumentsById: indexById(entities.billingDocuments),
      accountingDocumentsById: indexById(entities.accountingDocuments),
      clearingRecordsById: indexById(entities.clearingRecords),
    },
  };
}

async function findDeliveredNotBilled() {
  const { processStates } = await buildQueryContext();

  return processStates.deliveryItemStates.filter(
    (item) => item.state === "delivered_not_billed"
  );
}

async function findBilledNotCleared() {
  const { processStates } = await buildQueryContext();

  return processStates.deliveryItemStates.filter(
    (item) => item.state === "billed_not_cleared"
  );
}

async function getClearingStatus(billingDocumentId) {
  const { relationships, indexes } = await buildQueryContext();

  const billingDocument = indexes.billingDocumentsById[billingDocumentId] || null;

  if (!billingDocument) {
    return {
      found: false,
      billingDocumentId,
      status: "billing_document_not_found",
      evidence: null,
    };
  }

  const accountingDocumentId =
    relationships.billingToAccounting.accountingDocumentIdByBillingDocumentId[
      billingDocumentId
    ] || null;

  if (!accountingDocumentId) {
    return {
      found: true,
      billingDocumentId,
      status: "billed_not_accounted",
      evidence: {
        billingDocument,
        accountingDocument: null,
        clearingRecord: null,
      },
    };
  }

  const accountingDocument = indexes.accountingDocumentsById[accountingDocumentId] || null;
  const clearingRecordId =
    relationships.accountingToClearing.clearingRecordIdByAccountingDocumentId[
      accountingDocumentId
    ] || null;
  const clearingRecord = clearingRecordId
    ? indexes.clearingRecordsById[clearingRecordId] || null
    : null;

  return {
    found: true,
    billingDocumentId,
    status: clearingRecord ? "cleared" : "billed_not_cleared",
    evidence: {
      billingDocument,
      accountingDocument,
      clearingRecord,
    },
  };
}

async function getQuerySummary() {
  const [deliveredNotBilled, billedNotCleared, clearingStatusSample] =
    await Promise.all([
      findDeliveredNotBilled(),
      findBilledNotCleared(),
      getClearingStatus("90504248"),
    ]);

  return {
    deliveredNotBilled: {
      count: deliveredNotBilled.length,
      sample: deliveredNotBilled[0] || null,
    },
    billedNotCleared: {
      count: billedNotCleared.length,
      sample: billedNotCleared[0] || null,
    },
    clearingStatusSample,
  };
}

module.exports = {
  findDeliveredNotBilled,
  findBilledNotCleared,
  getClearingStatus,
  getQuerySummary,
};
