const entityModelService = require("../models/entityModelService");
const relationshipService = require("../relationships/relationshipService");

function indexById(records) {
  return Object.fromEntries(records.map((record) => [record.id, record]));
}

function getUniqueValues(values) {
  return Array.from(new Set(values.filter(Boolean)));
}

function buildDeliveryItemProcessStates({
  deliveryItems,
  billingItemsById,
  deliveryToBilling,
  billingToAccounting,
  accountingToClearing,
}) {
  return deliveryItems.map((deliveryItem) => {
    const billingItemIds =
      deliveryToBilling.billingItemsByDeliveryItemId[deliveryItem.id] || [];

    const billingDocumentIds = getUniqueValues(
      billingItemIds.map((billingItemId) => {
        const billingItem = billingItemsById[billingItemId];
        return billingItem ? billingItem.billingDocumentId : null;
      })
    );

    const accountingDocumentIds = getUniqueValues(
      billingDocumentIds.map(
        (billingDocumentId) =>
          billingToAccounting.accountingDocumentIdByBillingDocumentId[
            billingDocumentId
          ]
      )
    );

    const clearingRecordIds = getUniqueValues(
      accountingDocumentIds.map(
        (accountingDocumentId) =>
          accountingToClearing.clearingRecordIdByAccountingDocumentId[
            accountingDocumentId
          ]
      )
    );

    let state = "delivered_not_billed";

    if (billingItemIds.length > 0 && clearingRecordIds.length === 0) {
      state = "billed_not_cleared";
    }

    if (clearingRecordIds.length > 0) {
      state = "cleared";
    }

    return {
      entityType: "DeliveryItemProcessState",
      deliveryItemId: deliveryItem.id,
      state,
      evidence: {
        billingItemIds,
        billingDocumentIds,
        accountingDocumentIds,
        clearingRecordIds,
      },
    };
  });
}

async function loadProcessStates() {
  const entities = await entityModelService.loadCanonicalEntities();
  const relationships = await relationshipService.loadRelationships();

  const billingItemsById = indexById(entities.billingItems);

  const deliveryItemStates = buildDeliveryItemProcessStates({
    deliveryItems: entities.deliveryItems,
    billingItemsById,
    deliveryToBilling: relationships.deliveryToBilling,
    billingToAccounting: relationships.billingToAccounting,
    accountingToClearing: relationships.accountingToClearing,
  });

  return {
    deliveryItemStates,
  };
}

async function getProcessStateSummary() {
  const { deliveryItemStates } = await loadProcessStates();

  const counts = deliveryItemStates.reduce((summary, item) => {
    summary[item.state] = (summary[item.state] || 0) + 1;
    return summary;
  }, {});

  return {
    deliveryItemStates: {
      count: deliveryItemStates.length,
      counts,
      sample: deliveryItemStates[0] || null,
    },
  };
}

module.exports = {
  loadProcessStates,
  getProcessStateSummary,
};
