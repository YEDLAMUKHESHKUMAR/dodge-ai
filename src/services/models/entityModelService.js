const normalizationService = require("../normalization/normalizationService");
const { createSalesOrderItem } = require("../../models/entities/salesOrderItem");
const { createDeliveryItem } = require("../../models/entities/deliveryItem");
const { createBillingItem } = require("../../models/entities/billingItem");
const { createBillingDocument } = require("../../models/entities/billingDocument");
const { createAccountingDocument } = require("../../models/entities/accountingDocument");
const { createClearingRecord } = require("../../models/entities/clearingRecord");

function mapDatasetRecords(records, mapper) {
  return records.map((record) => mapper(record));
}

function groupRecordsBy(records, createKey) {
  const groups = new Map();

  for (const record of records) {
    const key = createKey(record);

    if (!groups.has(key)) {
      groups.set(key, []);
    }

    groups.get(key).push(record);
  }

  return groups;
}

async function loadCanonicalEntities() {
  const datasets = await normalizationService.loadAllNormalizedDatasets();

  const accountingDocumentGroups = groupRecordsBy(
    datasets.journalEntryItemsAccountsReceivable.normalizedRecords,
    (record) =>
      `${record.normalized.companyCode}:${record.normalized.fiscalYear}:${record.normalized.accountingDocument}`
  );

  const clearingRecordGroups = groupRecordsBy(
    datasets.paymentsAccountsReceivable.normalizedRecords,
    (record) =>
      `${record.normalized.companyCode}:${record.normalized.fiscalYear}:${record.normalized.accountingDocument}`
  );

  return {
    salesOrderItems: mapDatasetRecords(
      datasets.salesOrderItems.normalizedRecords,
      createSalesOrderItem
    ),
    deliveryItems: mapDatasetRecords(
      datasets.outboundDeliveryItems.normalizedRecords,
      createDeliveryItem
    ),
    billingItems: mapDatasetRecords(
      datasets.billingDocumentItems.normalizedRecords,
      createBillingItem
    ),
    billingDocuments: mapDatasetRecords(
      datasets.billingDocumentHeaders.normalizedRecords,
      createBillingDocument
    ),
    accountingDocuments: Array.from(accountingDocumentGroups.values()).map(
      (group) => createAccountingDocument(group)
    ),
    clearingRecords: Array.from(clearingRecordGroups.values()).map((group) =>
      createClearingRecord(group)
    ),
  };
}

async function getCanonicalEntitySummary() {
  const entities = await loadCanonicalEntities();

  return {
    salesOrderItems: {
      count: entities.salesOrderItems.length,
      sample: entities.salesOrderItems[0] || null,
    },
    deliveryItems: {
      count: entities.deliveryItems.length,
      sample: entities.deliveryItems[0] || null,
    },
    billingItems: {
      count: entities.billingItems.length,
      sample: entities.billingItems[0] || null,
    },
    billingDocuments: {
      count: entities.billingDocuments.length,
      sample: entities.billingDocuments[0] || null,
    },
    accountingDocuments: {
      count: entities.accountingDocuments.length,
      sample: entities.accountingDocuments[0] || null,
    },
    clearingRecords: {
      count: entities.clearingRecords.length,
      sample: entities.clearingRecords[0] || null,
    },
  };
}

module.exports = {
  loadCanonicalEntities,
  getCanonicalEntitySummary,
};
