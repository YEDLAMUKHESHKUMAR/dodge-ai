function createSalesOrderItem(normalizedRecord) {
  const { raw, normalized } = normalizedRecord;

  return {
    entityType: "SalesOrderItem",
    id: `${normalized.salesOrder}:${normalized.salesOrderItem}`,
    salesOrderId: normalized.salesOrder,
    itemNumber: normalized.salesOrderItem,
    materialId: normalized.material,
    productionPlantId: normalized.productionPlant,
    requestedQuantity: raw.requestedQuantity,
    requestedQuantityUnit: raw.requestedQuantityUnit,
    netAmount: raw.netAmount,
    currency: raw.transactionCurrency,
    itemCategory: raw.salesOrderItemCategory,
    storageLocation: raw.storageLocation,
    billingBlockReason: raw.itemBillingBlockReason || null,
    rejectionReason: raw.salesDocumentRjcnReason || null,
    raw,
    normalized,
  };
}

module.exports = {
  createSalesOrderItem,
};
