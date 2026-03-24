function createDeliveryItem(normalizedRecord) {
  const { raw, normalized } = normalizedRecord;

  return {
    entityType: "DeliveryItem",
    id: `${normalized.deliveryDocument}:${normalized.deliveryDocumentItem}`,
    deliveryDocumentId: normalized.deliveryDocument,
    itemNumber: normalized.deliveryDocumentItem,
    referenceSalesDocumentId: normalized.referenceSdDocument,
    referenceSalesDocumentItemNumber: normalized.referenceSdDocumentItem,
    plantId: normalized.plant,
    storageLocation: normalized.storageLocation,
    actualDeliveryQuantity: raw.actualDeliveryQuantity,
    deliveryQuantityUnit: raw.deliveryQuantityUnit,
    batch: raw.batch || null,
    billingBlockReason: raw.itemBillingBlockReason || null,
    raw,
    normalized,
  };
}

module.exports = {
  createDeliveryItem,
};
