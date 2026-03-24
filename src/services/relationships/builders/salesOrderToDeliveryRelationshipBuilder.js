function buildSalesOrderItemToDeliveryItemRelationships({
  salesOrderItems,
  deliveryItems,
}) {
  const salesOrderItemByJoinKey = new Map();

  for (const salesOrderItem of salesOrderItems) {
    const joinKey = `${salesOrderItem.salesOrderId}:${salesOrderItem.itemNumber}`;
    salesOrderItemByJoinKey.set(joinKey, salesOrderItem);
  }

  const edges = [];
  const deliveryItemsBySalesOrderItemId = {};
  const salesOrderItemIdByDeliveryItemId = {};
  const unresolvedDeliveryItems = [];

  for (const deliveryItem of deliveryItems) {
    const joinKey = `${deliveryItem.referenceSalesDocumentId}:${deliveryItem.referenceSalesDocumentItemNumber}`;
    const salesOrderItem = salesOrderItemByJoinKey.get(joinKey);

    if (!salesOrderItem) {
      unresolvedDeliveryItems.push(deliveryItem);
      continue;
    }

    const edge = {
      relationshipType: "salesOrderItemToDeliveryItem",
      from: salesOrderItem.id,
      to: deliveryItem.id,
    };

    edges.push(edge);

    if (!deliveryItemsBySalesOrderItemId[salesOrderItem.id]) {
      deliveryItemsBySalesOrderItemId[salesOrderItem.id] = [];
    }

    deliveryItemsBySalesOrderItemId[salesOrderItem.id].push(deliveryItem.id);
    salesOrderItemIdByDeliveryItemId[deliveryItem.id] = salesOrderItem.id;
  }

  return {
    edges,
    deliveryItemsBySalesOrderItemId,
    salesOrderItemIdByDeliveryItemId,
    unresolvedDeliveryItems,
  };
}

module.exports = {
  buildSalesOrderItemToDeliveryItemRelationships,
};
