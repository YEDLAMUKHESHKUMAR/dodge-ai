function createBillingDocument(normalizedRecord) {
  const { raw, normalized } = normalizedRecord;

  return {
    entityType: "BillingDocument",
    id: normalized.billingDocument,
    billingDocumentId: normalized.billingDocument,
    accountingDocumentId: normalized.accountingDocument,
    fiscalYear: normalized.fiscalYear,
    companyCode: normalized.companyCode,
    soldToPartyId: normalized.soldToParty,
    billingDocumentType: raw.billingDocumentType,
    billingDocumentDate: raw.billingDocumentDate,
    creationDate: raw.creationDate,
    isCancelled: raw.billingDocumentIsCancelled,
    cancelledBillingDocumentId: normalized.cancelledBillingDocument,
    totalNetAmount: raw.totalNetAmount,
    currency: raw.transactionCurrency,
    raw,
    normalized,
  };
}

module.exports = {
  createBillingDocument,
};
