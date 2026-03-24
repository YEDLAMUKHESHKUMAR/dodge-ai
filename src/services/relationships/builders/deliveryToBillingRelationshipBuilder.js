function buildDeliveryItemToBillingItemRelationships({
  deliveryItems,
  billingItems,
}) {
  const deliveryItemByJoinKey = new Map();

  for (const deliveryItem of deliveryItems) {
    const joinKey = `${deliveryItem.deliveryDocumentId}:${deliveryItem.itemNumber}`;
    deliveryItemByJoinKey.set(joinKey, deliveryItem);
  }

  const edges = [];
  const billingItemsByDeliveryItemId = {};
  const deliveryItemIdByBillingItemId = {};
  const unresolvedBillingItems = [];

  for (const billingItem of billingItems) {
    const joinKey = `${billingItem.referenceDeliveryDocumentId}:${billingItem.referenceDeliveryDocumentItemNumber}`;
    const deliveryItem = deliveryItemByJoinKey.get(joinKey);

    if (!deliveryItem) {
      unresolvedBillingItems.push(billingItem);
      continue;
    }

    const edge = {
      relationshipType: "deliveryItemToBillingItem",
      from: deliveryItem.id,
      to: billingItem.id,
    };

    edges.push(edge);

    if (!billingItemsByDeliveryItemId[deliveryItem.id]) {
      billingItemsByDeliveryItemId[deliveryItem.id] = [];
    }

    billingItemsByDeliveryItemId[deliveryItem.id].push(billingItem.id);
    deliveryItemIdByBillingItemId[billingItem.id] = deliveryItem.id;
  }

  return {
    edges,
    billingItemsByDeliveryItemId,
    deliveryItemIdByBillingItemId,
    unresolvedBillingItems,
  };
}

module.exports = {
  buildDeliveryItemToBillingItemRelationships,
};
