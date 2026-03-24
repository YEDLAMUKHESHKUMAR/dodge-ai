const NORMALIZATION_RULES = {
  salesOrderHeaders: {
    salesOrder: "numericId",
    soldToParty: "numericId",
  },
  salesOrderItems: {
    salesOrder: "numericId",
    salesOrderItem: "itemNumber",
    material: "textId",
    productionPlant: "textId",
  },
  salesOrderScheduleLines: {
    salesOrder: "numericId",
    salesOrderItem: "itemNumber",
    scheduleLine: "numericId",
  },
  outboundDeliveryHeaders: {
    deliveryDocument: "numericId",
    shippingPoint: "textId",
  },
  outboundDeliveryItems: {
    deliveryDocument: "numericId",
    deliveryDocumentItem: "itemNumber",
    referenceSdDocument: "numericId",
    referenceSdDocumentItem: "itemNumber",
    plant: "textId",
    storageLocation: "textId",
  },
  billingDocumentHeaders: {
    billingDocument: "numericId",
    cancelledBillingDocument: "numericId",
    accountingDocument: "numericId",
    fiscalYear: "numericId",
    soldToParty: "numericId",
    companyCode: "textId",
  },
  billingDocumentItems: {
    billingDocument: "numericId",
    billingDocumentItem: "itemNumber",
    referenceSdDocument: "numericId",
    referenceSdDocumentItem: "itemNumber",
    material: "textId",
  },
  billingDocumentCancellations: {
    billingDocument: "numericId",
    cancelledBillingDocument: "numericId",
    accountingDocument: "numericId",
    fiscalYear: "numericId",
    soldToParty: "numericId",
    companyCode: "textId",
  },
  journalEntryItemsAccountsReceivable: {
    accountingDocument: "numericId",
    accountingDocumentItem: "itemNumber",
    referenceDocument: "numericId",
    clearingAccountingDocument: "numericId",
    clearingDocFiscalYear: "numericId",
    fiscalYear: "numericId",
    customer: "numericId",
    companyCode: "textId",
  },
  paymentsAccountsReceivable: {
    accountingDocument: "numericId",
    accountingDocumentItem: "itemNumber",
    clearingAccountingDocument: "numericId",
    clearingDocFiscalYear: "numericId",
    invoiceReference: "numericId",
    invoiceReferenceFiscalYear: "numericId",
    salesDocument: "numericId",
    salesDocumentItem: "itemNumber",
    fiscalYear: "numericId",
    customer: "numericId",
    companyCode: "textId",
  },
  businessPartners: {
    businessPartner: "numericId",
    customer: "numericId",
  },
  businessPartnerAddresses: {
    businessPartner: "numericId",
    addressId: "numericId",
  },
  customerCompanyAssignments: {
    customer: "numericId",
    companyCode: "textId",
  },
  customerSalesAreaAssignments: {
    customer: "numericId",
    salesOrganization: "textId",
    distributionChannel: "textId",
    division: "textId",
  },
  products: {
    product: "textId",
  },
  productDescriptions: {
    product: "textId",
  },
  productPlants: {
    product: "textId",
    plant: "textId",
  },
  productStorageLocations: {
    product: "textId",
    plant: "textId",
    storageLocation: "textId",
  },
  plants: {
    plant: "textId",
    addressId: "numericId",
  },
};

module.exports = {
  NORMALIZATION_RULES,
};
