function createAccountingDocument(groupedRecords) {
  const [firstRecord] = groupedRecords;
  const { raw, normalized } = firstRecord;

  return {
    entityType: "AccountingDocument",
    id: `${normalized.companyCode}:${normalized.fiscalYear}:${normalized.accountingDocument}`,
    accountingDocumentId: normalized.accountingDocument,
    fiscalYear: normalized.fiscalYear,
    companyCode: normalized.companyCode,
    customerId: normalized.customer,
    referenceBillingDocumentId: normalized.referenceDocument,
    accountingDocumentType: raw.accountingDocumentType,
    postingDate: raw.postingDate,
    documentDate: raw.documentDate,
    clearingAccountingDocumentId: normalized.clearingAccountingDocument,
    clearingDocFiscalYear: normalized.clearingDocFiscalYear,
    itemCount: groupedRecords.length,
    rawRecords: groupedRecords.map((record) => record.raw),
    normalizedRecords: groupedRecords.map((record) => record.normalized),
  };
}

module.exports = {
  createAccountingDocument,
};
