function createBillingItem(normalizedRecord) {
  const { raw, normalized } = normalizedRecord;

  return {
    entityType: "BillingItem",
    id: `${normalized.billingDocument}:${normalized.billingDocumentItem}`,
    billingDocumentId: normalized.billingDocument,
    itemNumber: normalized.billingDocumentItem,
    referenceDeliveryDocumentId: normalized.referenceSdDocument,
    referenceDeliveryDocumentItemNumber: normalized.referenceSdDocumentItem,
    materialId: normalized.material,
    billingQuantity: raw.billingQuantity,
    billingQuantityUnit: raw.billingQuantityUnit,
    netAmount: raw.netAmount,
    currency: raw.transactionCurrency,
    raw,
    normalized,
  };
}

module.exports = {
  createBillingItem,
};
