function buildAccountingDocumentToClearingRelationships({
  accountingDocuments,
  clearingRecords,
}) {
  const clearingRecordByJoinKey = new Map();

  for (const clearingRecord of clearingRecords) {
    const joinKey = `${clearingRecord.companyCode}:${clearingRecord.fiscalYear}:${clearingRecord.accountingDocumentId}`;
    clearingRecordByJoinKey.set(joinKey, clearingRecord);
  }

  const edges = [];
  const clearingRecordIdByAccountingDocumentId = {};
  const accountingDocumentIdsByClearingRecordId = {};
  const unresolvedAccountingDocuments = [];

  for (const accountingDocument of accountingDocuments) {
    const joinKey = `${accountingDocument.companyCode}:${accountingDocument.fiscalYear}:${accountingDocument.accountingDocumentId}`;
    const clearingRecord = clearingRecordByJoinKey.get(joinKey);

    if (!clearingRecord) {
      unresolvedAccountingDocuments.push(accountingDocument);
      continue;
    }

    const edge = {
      relationshipType: "accountingDocumentToClearingRecord",
      from: accountingDocument.id,
      to: clearingRecord.id,
    };

    edges.push(edge);
    clearingRecordIdByAccountingDocumentId[accountingDocument.id] =
      clearingRecord.id;

    if (!accountingDocumentIdsByClearingRecordId[clearingRecord.id]) {
      accountingDocumentIdsByClearingRecordId[clearingRecord.id] = [];
    }

    accountingDocumentIdsByClearingRecordId[clearingRecord.id].push(
      accountingDocument.id
    );
  }

  return {
    edges,
    clearingRecordIdByAccountingDocumentId,
    accountingDocumentIdsByClearingRecordId,
    unresolvedAccountingDocuments,
  };
}

module.exports = {
  buildAccountingDocumentToClearingRelationships,
};
