function buildBillingDocumentToAccountingDocumentRelationships({
  billingDocuments,
  accountingDocuments,
}) {
  const accountingDocumentByJoinKey = new Map();

  for (const accountingDocument of accountingDocuments) {
    const joinKey = `${accountingDocument.companyCode}:${accountingDocument.fiscalYear}:${accountingDocument.accountingDocumentId}`;
    accountingDocumentByJoinKey.set(joinKey, accountingDocument);
  }

  const edges = [];
  const accountingDocumentIdByBillingDocumentId = {};
  const billingDocumentIdsByAccountingDocumentId = {};
  const unresolvedBillingDocuments = [];

  for (const billingDocument of billingDocuments) {
    const joinKey = `${billingDocument.companyCode}:${billingDocument.fiscalYear}:${billingDocument.accountingDocumentId}`;
    const accountingDocument = accountingDocumentByJoinKey.get(joinKey);

    if (!accountingDocument) {
      unresolvedBillingDocuments.push(billingDocument);
      continue;
    }

    const edge = {
      relationshipType: "billingDocumentToAccountingDocument",
      from: billingDocument.id,
      to: accountingDocument.id,
    };

    edges.push(edge);
    accountingDocumentIdByBillingDocumentId[billingDocument.id] = accountingDocument.id;

    if (!billingDocumentIdsByAccountingDocumentId[accountingDocument.id]) {
      billingDocumentIdsByAccountingDocumentId[accountingDocument.id] = [];
    }

    billingDocumentIdsByAccountingDocumentId[accountingDocument.id].push(
      billingDocument.id
    );
  }

  return {
    edges,
    accountingDocumentIdByBillingDocumentId,
    billingDocumentIdsByAccountingDocumentId,
    unresolvedBillingDocuments,
  };
}

module.exports = {
  buildBillingDocumentToAccountingDocumentRelationships,
};
