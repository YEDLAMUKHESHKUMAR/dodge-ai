const entityModelService = require("../models/entityModelService");
const {
  buildSalesOrderItemToDeliveryItemRelationships,
} = require("./builders/salesOrderToDeliveryRelationshipBuilder");
const {
  buildDeliveryItemToBillingItemRelationships,
} = require("./builders/deliveryToBillingRelationshipBuilder");
const {
  buildBillingDocumentToAccountingDocumentRelationships,
} = require("./builders/billingToAccountingRelationshipBuilder");
const {
  buildAccountingDocumentToClearingRelationships,
} = require("./builders/accountingToClearingRelationshipBuilder");

async function loadRelationships() {
  const entities = await entityModelService.loadCanonicalEntities();

  const salesOrderToDelivery =
    buildSalesOrderItemToDeliveryItemRelationships(entities);
  const deliveryToBilling =
    buildDeliveryItemToBillingItemRelationships(entities);
  const billingToAccounting =
    buildBillingDocumentToAccountingDocumentRelationships(entities);
  const accountingToClearing =
    buildAccountingDocumentToClearingRelationships(entities);

  return {
    salesOrderToDelivery,
    deliveryToBilling,
    billingToAccounting,
    accountingToClearing,
  };
}

async function getRelationshipSummary() {
  const relationships = await loadRelationships();
  const {
    salesOrderToDelivery,
    deliveryToBilling,
    billingToAccounting,
    accountingToClearing,
  } = relationships;

  return {
    salesOrderToDelivery: {
      edgeCount: salesOrderToDelivery.edges.length,
      unresolvedDeliveryItemCount:
        salesOrderToDelivery.unresolvedDeliveryItems.length,
      sampleEdge: salesOrderToDelivery.edges[0] || null,
    },
    deliveryToBilling: {
      edgeCount: deliveryToBilling.edges.length,
      unresolvedBillingItemCount:
        deliveryToBilling.unresolvedBillingItems.length,
      sampleEdge: deliveryToBilling.edges[0] || null,
    },
    billingToAccounting: {
      edgeCount: billingToAccounting.edges.length,
      unresolvedBillingDocumentCount:
        billingToAccounting.unresolvedBillingDocuments.length,
      sampleEdge: billingToAccounting.edges[0] || null,
    },
    accountingToClearing: {
      edgeCount: accountingToClearing.edges.length,
      unresolvedAccountingDocumentCount:
        accountingToClearing.unresolvedAccountingDocuments.length,
      sampleEdge: accountingToClearing.edges[0] || null,
    },
  };
}

module.exports = {
  loadRelationships,
  getRelationshipSummary,
};
