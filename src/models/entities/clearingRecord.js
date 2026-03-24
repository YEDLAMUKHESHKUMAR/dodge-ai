function createClearingRecord(groupedRecords) {
  const [firstRecord] = groupedRecords;
  const { raw, normalized } = firstRecord;

  return {
    entityType: "ClearingRecord",
    id: `${normalized.companyCode}:${normalized.fiscalYear}:${normalized.accountingDocument}`,
    accountingDocumentId: normalized.accountingDocument,
    fiscalYear: normalized.fiscalYear,
    companyCode: normalized.companyCode,
    customerId: normalized.customer,
    clearingAccountingDocumentId: normalized.clearingAccountingDocument,
    clearingDocFiscalYear: normalized.clearingDocFiscalYear,
    clearingDate: raw.clearingDate,
    postingDate: raw.postingDate,
    documentDate: raw.documentDate,
    amountInTransactionCurrency: raw.amountInTransactionCurrency,
    transactionCurrency: raw.transactionCurrency,
    itemCount: groupedRecords.length,
    rawRecords: groupedRecords.map((record) => record.raw),
    normalizedRecords: groupedRecords.map((record) => record.normalized),
  };
}

module.exports = {
  createClearingRecord,
};
