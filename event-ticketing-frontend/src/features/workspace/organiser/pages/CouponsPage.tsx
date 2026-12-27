import ApiResourcePage from '../../shared/components/ApiResourcePage'
import type { PageSpec, WorkspacePageProps } from '../../shared/types'

const pageSpec: PageSpec = {
    title: 'Promotions',
    description: 'Create promotions, see how often they are used, and update existing offers.',
    endpoint: '/organiser/coupons/',
    operations: [
      {
        label: 'Create coupon',
        method: 'POST',
        path: '/organiser/coupons/',
        fields: [
          { key: 'event_id', label: 'Optional event', kind: 'number', placeholder: 'Search by event title or reference', helpText: 'Leave blank to make this promotion available across your events.' },
          { key: 'code', label: 'Coupon code', required: true },
          { key: 'discount_type', label: 'Discount type', kind: 'select', options: ['PERCENTAGE', 'FIXED_AMOUNT'], required: true },
          { key: 'discount_value', label: 'Discount value', kind: 'number', required: true },
          { key: 'minimum_amount', label: 'Minimum order', kind: 'number', defaultValue: '0' },
          { key: 'maximum_discount', label: 'Maximum discount', kind: 'number' },
          { key: 'usage_limit', label: 'Usage limit', kind: 'number' },
          { key: 'valid_from', label: 'Valid from', kind: 'datetime', required: true },
          { key: 'valid_until', label: 'Valid until', kind: 'datetime', required: true },
          { key: 'is_active', label: 'Active', kind: 'checkbox', defaultValue: 'true' },
        ],
      },
      {
        label: 'Update coupon',
        method: 'PATCH',
        path: '/organiser/coupons/{coupon_id}/',
        fields: [
          { key: 'coupon_id', label: 'Promotion', kind: 'number', scope: 'path', required: true },
          { key: 'is_active', label: 'Active', kind: 'checkbox' },
          { key: 'usage_limit', label: 'Usage limit', kind: 'number' },
          { key: 'valid_until', label: 'Valid until', kind: 'datetime' },
        ],
      },
      { label: 'View coupon details', method: 'GET', path: '/organiser/coupons/{coupon_id}/', fields: [{ key: 'coupon_id', label: 'Promotion', kind: 'number', scope: 'path', required: true }] },
    ],
  }

export default function CouponsPage(props: WorkspacePageProps) {
  return <ApiResourcePage {...props} spec={pageSpec} />
}
