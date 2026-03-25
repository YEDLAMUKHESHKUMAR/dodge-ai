import React from 'react'

const FIELD_LABELS = {
  salesOrder: 'Sales Order', salesOrderType: 'Type', salesOrganization: 'Sales Org',
  soldToParty: 'Customer', creationDate: 'Created', totalNetAmount: 'Net Amount',
  overallDeliveryStatus: 'Delivery Status', overallOrdReltdBillgStatus: 'Billing Status',
  transactionCurrency: 'Currency', requestedDeliveryDate: 'Req. Delivery',
  customerPaymentTerms: 'Payment Terms', incotermsClassification: 'Incoterms',
  billingDocument: 'Billing Doc', billingDocumentType: 'Type',
  billingDocumentDate: 'Billing Date', billingDocumentIsCancelled: 'Cancelled',
  accountingDocument: 'Accounting Doc', companyCode: 'Company',
  fiscalYear: 'Fiscal Year', cancelledBillingDocument: 'Cancels Doc',
  deliveryDocument: 'Delivery Doc', overallGoodsMovementStatus: 'Goods Mvmt',
  overallPickingStatus: 'Picking Status', shippingPoint: 'Shipping Point',
  actualGoodsMovementDate: 'Goods Mvmt Date', deliveryBlockReason: 'Block Reason',
  businessPartner: 'Partner ID', businessPartnerName: 'Name',
  businessPartnerCategory: 'Category', businessPartnerIsBlocked: 'Blocked',
  isMarkedForArchiving: 'Archived', lastChangeDate: 'Last Changed',
  product: 'Product ID', productType: 'Type', productOldId: 'Legacy ID',
  grossWeight: 'Gross Weight', weightUnit: 'Weight Unit', netWeight: 'Net Weight',
  productGroup: 'Product Group', baseUnit: 'Base Unit', division: 'Division',
  isMarkedForDeletion: 'Deleted', description: 'Description',
  plant: 'Plant', plantName: 'Plant Name',
  factoryCalendar: 'Calendar',
  glAccount: 'GL Account', referenceDocument: 'Reference Doc',
  amountInTransactionCurrency: 'Amount', customer: 'Customer',
  postingDate: 'Posting Date', clearingDate: 'Clearing Date',
  clearingAccountingDocument: 'Clearing Doc', profitCenter: 'Profit Center',
  accountingDocumentType: 'Doc Type',
  material: 'Material', requestedQuantity: 'Qty', requestedQuantityUnit: 'Unit',
  netAmount: 'Net Amount', materialGroup: 'Material Group', productionPlant: 'Plant',
  storageLocation: 'Storage Loc', salesOrderItem: 'Item',
  billingQuantity: 'Qty', billingQuantityUnit: 'Unit',
  billingDocumentItem: 'Item', referenceSdDocument: 'Ref. Document',
  deliveryDocumentItem: 'Item', actualDeliveryQuantity: 'Qty', deliveryQuantityUnit: 'Unit',
}

const STATUS_BADGES = {
  overallDeliveryStatus: { A: { label: 'Not Started', color: '#E74C3C' }, B: { label: 'Partial', color: '#F39C12' }, C: { label: 'Complete', color: '#2ECC71' }, '': { label: 'N/A', color: '#95A5A6' } },
  overallGoodsMovementStatus: { A: { label: 'Not Started', color: '#E74C3C' }, B: { label: 'Partial', color: '#F39C12' }, C: { label: 'Complete', color: '#2ECC71' } },
  overallPickingStatus: { A: { label: 'Not Started', color: '#E74C3C' }, B: { label: 'Partial', color: '#F39C12' }, C: { label: 'Complete', color: '#2ECC71' } },
}

function formatValue(key, val) {
  if (val === null || val === undefined || val === '') return '—'
  if (typeof val === 'boolean' || val === 0 || val === 1) {
    if (['businessPartnerIsBlocked', 'isMarkedForArchiving', 'isMarkedForDeletion', 'billingDocumentIsCancelled'].includes(key)) {
      const v = val === true || val === 1
      return <span style={{ color: v ? '#E74C3C' : '#2ECC71', fontWeight: 600 }}>{v ? 'Yes' : 'No'}</span>
    }
  }
  if (STATUS_BADGES[key] && STATUS_BADGES[key][val]) {
    const b = STATUS_BADGES[key][val]
    return <span style={{ background: b.color + '22', color: b.color, padding: '2px 8px', borderRadius: 4, fontSize: 11, fontWeight: 600 }}>{b.label}</span>
  }
  if (typeof val === 'string' && val.includes('T00:00:00.000Z')) {
    return val.split('T')[0]
  }
  if (typeof val === 'number' && key.toLowerCase().includes('amount')) {
    return val.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  }
  return String(val)
}

const SKIP_KEYS = ['id', 'type', 'nodeId', 'label', 'color', 'typeLabel', 'x', 'y', 'vx', 'vy', 'index', '__indexColor']

export default function NodeDetail({ node, onClose }) {
  if (!node) return null

  const data = node.data || {}
  const entries = Object.entries(data).filter(([k]) => !SKIP_KEYS.includes(k) && data[k] !== '' && data[k] !== null)

  return (
    <div style={{
      position: 'absolute', top: 60, right: 16, width: 280, zIndex: 20,
      background: '#1a1d2e', border: '1px solid #2e3150',
      borderRadius: 10, boxShadow: '0 12px 40px rgba(0,0,0,0.5)',
      maxHeight: 'calc(100% - 80px)', display: 'flex', flexDirection: 'column'
    }}>
      <div style={{
        padding: '12px 14px', borderBottom: '1px solid #2e3150',
        display: 'flex', alignItems: 'center', gap: 8, flexShrink: 0
      }}>
        <span style={{
          width: 12, height: 12, borderRadius: '50%',
          background: node.color, flexShrink: 0
        }} />
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 10, color: '#8892b0', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em' }}>
            {node.typeLabel}
          </div>
          <div style={{ fontSize: 13, fontWeight: 600, color: '#e2e8f0', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {node.label}
          </div>
        </div>
        <button
          onClick={onClose}
          style={{ background: 'none', border: 'none', color: '#8892b0', cursor: 'pointer', fontSize: 18, lineHeight: 1, padding: '0 2px', flexShrink: 0 }}
        >×</button>
      </div>

      <div style={{ overflowY: 'auto', padding: '10px 14px 14px' }}>
        <div style={{ fontSize: 10, color: '#8892b0', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em', marginBottom: 8 }}>Properties</div>
        {entries.length === 0 && (
          <div style={{ color: '#8892b0', fontSize: 12 }}>No additional properties.</div>
        )}
        {entries.map(([key, val]) => (
          <div key={key} style={{ marginBottom: 8 }}>
            <div style={{ fontSize: 10, color: '#8892b0', marginBottom: 2 }}>
              {FIELD_LABELS[key] || key}
            </div>
            <div style={{ fontSize: 12, color: '#e2e8f0', wordBreak: 'break-all' }}>
              {formatValue(key, val)}
            </div>
          </div>
        ))}
      </div>

      <div style={{ padding: '8px 14px', borderTop: '1px solid #2e3150', fontSize: 10, color: '#8892b0', flexShrink: 0 }}>
        Click to expand neighbors
      </div>
    </div>
  )
}
