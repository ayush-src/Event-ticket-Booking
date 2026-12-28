import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronDown,
  FileText,
  Info,
  LoaderCircle,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  X,
} from 'lucide-react'
import { apiRequest } from '../../../../api'
import PaginationControls from '../../../../shared/components/PaginationControls'
import { resourceRows } from '../formatters'
import { referenceLookupForField, UNSELECTED_REFERENCE } from '../referenceLookups'
import ReferenceSearchField from './ReferenceSearchField'
import type { FieldSpec, Operation, PageSpec, WorkspacePageProps, WorkspaceRole } from '../types'

type Notice = { tone: 'success' | 'info'; message: string }

type SeatRowDraft = {
  row_label: string
  seat_numbers: string
  seat_type: string
  is_accessible: boolean
}

const fieldLabelOverrides: Record<string, string> = {
  id: 'Reference number',
  user_id: 'Account',
  event_id: 'Event',
  booking_id: 'Booking',
  reservation_id: 'Reservation',
  payment_id: 'Payment',
  refund_id: 'Refund',
  venue_id: 'Venue',
  section_id: 'Section',
  seat_id: 'Venue seat',
  event_seat_id: 'Event seat',
  ticket_category_id: 'Ticket type',
  coupon_id: 'Promotion',
  notification_id: 'Update',
}

const optionLabelOverrides: Record<string, string> = {
  ADMIN: 'Administrator',
  ADMINISTRATOR: 'Administrator',
  ORGANISER: 'Event organiser',
  BOOKING_STAFF: 'Booking staff',
  CUSTOMER: 'Customer',
  VIP: 'VIP',
  UPI: 'UPI',
  NET_BANKING: 'Net banking',
  CARD: 'Credit or debit card',
  AVAILABLE: 'Available',
  BOOKED: 'Booked',
  HELD: 'On hold',
  BLOCKED: 'Blocked',
  PENDING: 'Pending',
  CONFIRMED: 'Confirmed',
  CANCELLED: 'Cancelled',
  CANCELED: 'Cancelled',
  EXPIRED: 'Expired',
  FAILED: 'Failed',
  SUCCESS: 'Successful',
}

const dataLabelOverrides: Record<string, string> = {
  first_name: 'First name',
  last_name: 'Last name',
  email: 'Email address',
  role: 'Account type',
  is_active: 'Account status',
  start_datetime: 'Starts',
  end_datetime: 'Ends',
  booking_start: 'Bookings open',
  booking_end: 'Bookings close',
  sale_start: 'Tickets on sale from',
  sale_end: 'Tickets on sale until',
  available_seats: 'Seats available',
  min_price: 'Starting price',
  base_price: 'Ticket price',
  total_quantity: 'Total tickets',
  category: 'Category',
  venue: 'Venue',
  section_type: 'Section',
  seat_type: 'Seat type',
  event_title: 'Event',
  description: 'Details',
  discount_value: 'Discount',
  minimum_amount: 'Minimum order',
  used_count: 'Times used',
  valid_from: 'Starts',
  valid_until: 'Expires',
  created_at: 'Created',
  updated_at: 'Last updated',
  booked_at: 'Booking date',
  expires_at: 'Hold expires',
  final_amount: 'Total paid',
  is_read: 'Read',
}

const titleKeys = [
  'event_title',
  'title',
  'name',
  'booking_reference',
  'reservation_reference',
  'username',
  'email',
  'code',
  'ticket_code',
  'transaction_reference',
]

const referenceKeys = [
  'id',
  'pk',
  'event_id',
  'booking_id',
  'reservation_id',
  'payment_id',
  'user_id',
  'venue_id',
  'section_id',
  'seat_id',
  'event_seat_id',
  'ticket_category_id',
  'coupon_id',
  'notification_id',
  'refund_id',
]

function humanize(value: string) {
  const normalized = value.trim().replaceAll('_', ' ')
  if (!normalized) return ''
  const override = optionLabelOverrides[value.trim().toUpperCase()]
  if (override) return override
  return normalized.toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function fieldLabel(field: Pick<FieldSpec, 'key' | 'label'>) {
  return fieldLabelOverrides[field.key] || field.label
    .replace(/\bID\b/gi, 'reference')
    .replace(/\bURL\b/gi, 'link')
    .replace(/\bJSON\b/gi, '')
    .replace(/\s+/g, ' ')
    .trim()
}

function isHiddenField(key: string) {
  const normalized = key.toLowerCase()
  return normalized === 'id'
    || normalized === 'pk'
    || normalized.endsWith('_id')
    || normalized.includes('password')
    || normalized.includes('token')
    || normalized.includes('secret')
    || normalized === 'banner_image'
    || normalized === 'currency'
    || normalized.endsWith('_url')
    || normalized === 'url'
}

function dataFieldLabel(key: string) {
  return dataLabelOverrides[key] || humanize(key)
}

function formatDate(value: string) {
  const date = new Date(value)
  if (!Number.isFinite(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    ...(value.includes('T') ? { timeStyle: 'short' as const } : {}),
  }).format(date)
}

function displayValue(value: unknown, key = '', currency = 'USD'): string {
  if (value === null || value === undefined || value === '') return 'Not provided'
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (Array.isArray(value)) {
    return value.map((item) => displayValue(item, key, currency)).filter(Boolean).join(' · ') || 'None'
  }
  if (typeof value === 'object') {
    const entries = Object.entries(value as Record<string, unknown>)
      .filter(([childKey]) => !isHiddenField(childKey))
    const primaryKey = ['name', 'title', 'event_title', 'label', 'code', 'booking_reference']
      .find((childKey) => typeof (value as Record<string, unknown>)[childKey] === 'string')
    if (primaryKey) {
      const secondary = entries
        .filter(([childKey]) => childKey !== primaryKey && ['city', 'state', 'country'].includes(childKey))
        .slice(0, 2)
        .map(([, childValue]) => displayValue(childValue, '', currency))
      return [displayValue((value as Record<string, unknown>)[primaryKey], primaryKey, currency), ...secondary].join(' · ')
    }
    return entries.slice(0, 4)
      .map(([childKey, childValue]) => `${dataFieldLabel(childKey)}: ${displayValue(childValue, childKey, currency)}`)
      .join(' · ') || 'Details available'
  }
  if (key === 'currency') return String(value).toUpperCase()
  if (typeof value === 'number' || (typeof value === 'string' && value.trim() && Number.isFinite(Number(value)))) {
    const amount = Number(value)
    if (/(amount|price|fee|revenue|subtotal|tax|discount)/i.test(key)) {
      try {
        return new Intl.NumberFormat(undefined, { style: 'currency', currency }).format(amount)
      } catch {
        return `${currency} ${amount.toFixed(2)}`
      }
    }
  }
  if (typeof value === 'string') {
    if (/(?:_at|_date|_datetime|_start|_end|expires_at|valid_until)$/i.test(key)) return formatDate(value)
    if (/(status|type|method|role|section_type|seat_type)$/i.test(key)) return humanize(value)
    return value
  }
  return String(value)
}

function recordTitle(record: Record<string, unknown>, index: number, title: string) {
  for (const key of titleKeys.slice(0, 5)) {
    const value = record[key]
    if (typeof value === 'string' && value.trim()) return value
  }
  const personName = [record.first_name, record.last_name]
    .filter((value): value is string => typeof value === 'string' && Boolean(value.trim()))
    .join(' ')
  if (personName) return personName
  for (const key of titleKeys.slice(5)) {
    const value = record[key]
    if (typeof value === 'string' && value.trim()) return value
  }
  return `${title} ${index + 1}`
}

function recordReference(record: Record<string, unknown>) {
  const key = referenceKeys.find((candidate) => record[candidate] !== null && record[candidate] !== undefined)
  return key ? String(record[key]) : ''
}

function recordStatus(record: Record<string, unknown>) {
  if (typeof record.status === 'string') return humanize(record.status)
  if (typeof record.is_active === 'boolean') return record.is_active ? 'Active' : 'Inactive'
  return ''
}

function RecordCard({
  record,
  index,
  title,
}: {
  record: Record<string, unknown>
  index: number
  title: string
}) {
  const currency = typeof record.currency === 'string' ? record.currency : 'USD'
  const cardTitleKey = titleKeys.find((key) => typeof record[key] === 'string' && record[key])
  const status = recordStatus(record)
  const fields = Object.entries(record).filter(([key]) => (
    !isHiddenField(key)
    && key !== cardTitleKey
    && key !== 'status'
    && key !== 'is_active'
  ))
  const visibleFields = fields.slice(0, 6)
  const additionalFields = fields.slice(6)
  const reference = recordReference(record)

  return (
    <article className="resource-card">
      <header className="resource-card-heading">
        <div>
          <h3>{recordTitle(record, index, title)}</h3>
          {reference && <span className="resource-reference">Reference {reference}</span>}
        </div>
        {status && <span className={`resource-status status-${status.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`}>{status}</span>}
      </header>
      {visibleFields.length > 0
        ? <dl className="resource-details">{visibleFields.map(([key, value]) => (
          <div key={key}>
            <dt>{dataFieldLabel(key)}</dt>
            <dd>{displayValue(value, key, currency)}</dd>
          </div>
        ))}</dl>
        : <p className="resource-no-details">No extra details are available.</p>}
      {additionalFields.length > 0 && <details className="resource-more">
        <summary>More details</summary>
        <dl className="resource-details">{additionalFields.map(([key, value]) => (
          <div key={key}>
            <dt>{dataFieldLabel(key)}</dt>
            <dd>{displayValue(value, key, currency)}</dd>
          </div>
        ))}</dl>
      </details>}
    </article>
  )
}

function RecordList({ data, title }: { data: unknown; title: string }) {
  const rows = resourceRows(data)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  if (!rows.length) {
    return <div className="workspace-empty"><span><FileText size={21} /></span><strong>Nothing to show yet</strong><p>Refresh the list or try a different search.</p></div>
  }
  const pageCount = Math.max(1, Math.ceil(rows.length / pageSize))
  const currentPage = Math.min(page, pageCount)
  const visibleRows = rows.slice((currentPage - 1) * pageSize, currentPage * pageSize)
  return (
    <div className="resource-list-wrap">
      <div className="resource-list">
        {visibleRows.map((row, index) => <RecordCard key={String(row.id ?? row.pk ?? (currentPage - 1) * pageSize + index)} record={row} index={(currentPage - 1) * pageSize + index} title={title} />)}
      </div>
      <PaginationControls
        total={rows.length}
        page={currentPage}
        pageSize={pageSize}
        onPageChange={setPage}
        onPageSizeChange={(size) => { setPageSize(size); setPage(1) }}
      />
    </div>
  )
}

function successMessage(operation: Operation, values: Record<string, string>) {
  if (operation.label === 'Create account') {
    const role = values.role?.toUpperCase()
    if (role === 'BOOKING_STAFF') return 'New staff account created successfully.'
    return `New ${humanize(role || 'user').toLowerCase()} account created successfully.`
  }
  const specificMessages: Record<string, string> = {
    'Create a new event': 'Your event draft has been created.',
    'Edit event details': 'Your event details have been saved.',
    'Change event dates': 'The event schedule has been updated.',
    'Add seats to event': 'Seats have been added to the event.',
    'Change seat availability': 'Seat availability has been updated.',
    'Assign a staff member': 'Staff member assigned successfully.',
  }
  if (specificMessages[operation.label]) return specificMessages[operation.label]

  const [verb, ...subjectParts] = operation.label.split(' ')
  const subject = subjectParts.join(' ').replace(/^(a|an|the) /i, '')
  const sentenceSubject = humanize(subject).toLowerCase().replace(/^\w/, (letter) => letter.toUpperCase())
  const messages: Record<string, string> = {
    Create: `${sentenceSubject} created successfully.`,
    Add: `${sentenceSubject} added successfully.`,
    Update: 'Your changes have been saved.',
    Change: 'Your changes have been saved.',
    Publish: `${sentenceSubject} published successfully.`,
    Postpone: `${sentenceSubject} rescheduled successfully.`,
    Cancel: `${sentenceSubject} cancelled successfully.`,
    Release: `${sentenceSubject} released successfully.`,
    Remove: `${sentenceSubject} removed successfully.`,
    Assign: `${sentenceSubject} has been assigned successfully.`,
    Edit: `${sentenceSubject} saved successfully.`,
    Suspend: `${sentenceSubject} access suspended.`,
    Activate: `${sentenceSubject} activated successfully.`,
    Generate: `${sentenceSubject} created successfully.`,
    Verify: `${sentenceSubject} verified successfully.`,
    Check: `${sentenceSubject} completed successfully.`,
    Mark: operation.label === 'Mark all as read'
      ? 'All updates marked as read.'
      : `${humanize(subject.replace(/ read$/i, '')).toLowerCase().replace(/^\w/, (letter) => letter.toUpperCase())} marked as read.`,
    Record: `${sentenceSubject} recorded successfully.`,
    Issue: `${sentenceSubject} issued successfully.`,
    Deactivate: 'Your account has been deactivated.',
  }
  return messages[verb] || `${operation.label} completed successfully.`
}

function resultMessage(operation: Operation) {
  if (operation.label === 'View price breakdown') return 'Here is your price breakdown.'
  if (operation.label === 'Check promo code') return 'This promo code is valid.'
  if (operation.label === 'Check ticket availability') return 'Here is the latest ticket availability.'
  if (operation.label === 'Find available seats') return 'Here are the seats available for your event.'
  return 'Here are the details you requested.'
}

function submitLabel(operation: Operation) {
  const readLabels: Record<string, string> = {
    'View price breakdown': 'Show my price',
    'Check promo code': 'Check promo code',
    'Check ticket availability': 'Check availability',
    'Find available seats': 'Find seats',
    'Browse event categories': 'Browse categories',
    'Count unread updates': 'Show unread count',
  }
  if (readLabels[operation.label]) return readLabels[operation.label]
  if (operation.method === 'GET') {
    if (operation.label.toLowerCase().startsWith('filter')) return 'Show results'
    if (/^(view|review|search|browse|show|look up)/i.test(operation.label)) return operation.label
    return `Show ${operation.label.toLowerCase()}`
  }
  return operation.label
}

function seatRows(value: string): SeatRowDraft[] {
  try {
    const parsed: unknown = JSON.parse(value)
    if (!Array.isArray(parsed)) return []
    return parsed.filter((row): row is SeatRowDraft => Boolean(row) && typeof row === 'object')
  } catch {
    return []
  }
}

function SeatRowsEditor({ value, onChange }: { value: string; onChange: (nextValue: string) => void }) {
  const rows = seatRows(value)
  const updateRows = (nextRows: SeatRowDraft[]) => onChange(JSON.stringify(nextRows))

  return (
    <div className="seat-rows-editor">
      {rows.map((row, index) => <div className="seat-row-editor" key={index}>
        <div className="seat-row-inputs">
          <label>Row label<input value={row.row_label} placeholder="A" onChange={(event) => updateRows(rows.map((item, rowIndex) => rowIndex === index ? { ...item, row_label: event.target.value } : item))} /></label>
          <label>Seat numbers<input value={row.seat_numbers} placeholder="1, 2, 3" onChange={(event) => updateRows(rows.map((item, rowIndex) => rowIndex === index ? { ...item, seat_numbers: event.target.value } : item))} /></label>
          <label>Seat type<select value={row.seat_type} onChange={(event) => updateRows(rows.map((item, rowIndex) => rowIndex === index ? { ...item, seat_type: event.target.value } : item))}>
            <option value="STANDARD">Standard</option><option value="PREMIUM">Premium</option><option value="VIP">VIP</option><option value="ACCESSIBLE">Accessible</option>
          </select></label>
          <label className="seat-accessible"><input type="checkbox" checked={row.is_accessible} onChange={(event) => updateRows(rows.map((item, rowIndex) => rowIndex === index ? { ...item, is_accessible: event.target.checked } : item))} /> Accessible seating</label>
        </div>
        <button className="seat-row-remove" type="button" aria-label={`Remove row ${row.row_label || index + 1}`} onClick={() => updateRows(rows.filter((_, rowIndex) => rowIndex !== index))}><Trash2 size={16} /></button>
      </div>)}
      <p className="field-help">Enter seat numbers separated by commas, for example 1, 2, 3.</p>
      <button className="workspace-button secondary add-seat-row" type="button" onClick={() => updateRows([...rows, { row_label: '', seat_numbers: '', seat_type: 'STANDARD', is_accessible: false }])}><Plus size={15} /> Add a row</button>
    </div>
  )
}

function FieldInput({
  field,
  operation,
  role,
  values,
  value,
  currentData,
  onChange,
}: {
  field: FieldSpec
  operation: Operation
  role: WorkspaceRole
  values: Record<string, string>
  value: string
  currentData: unknown
  onChange: (value: string) => void
}) {
  const label = fieldLabel(field)
  const helpText = field.helpText

  if (field.kind === 'seatRows') {
    return <div className="operation-field wide-field">
      <span className="field-label">{label}{field.required && <b> *</b>}</span>
      {helpText && <span className="field-help">{helpText}</span>}
      <SeatRowsEditor value={value} onChange={onChange} />
    </div>
  }

  if (field.key.endsWith('_id') || field.key === 'entity_id' || field.lookup) {
    return <label className="reference-field">
      <span>{label}{field.required && <b> *</b>}</span>
      <ReferenceSearchField
        field={field}
        operation={operation}
        role={role}
        values={values}
        value={value}
        currentData={currentData}
        onChange={onChange}
      />
    </label>
  }

  return <label className={field.kind === 'textarea' ? 'wide-field' : ''}>
    <span>{label}{field.required && <b> *</b>}</span>
    {field.kind === 'select'
      ? <select required={field.required} value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">Select an option</option>{field.options?.map((option) => <option key={option} value={option}>{humanize(option)}</option>)}
      </select>
      : field.kind === 'textarea'
        ? <textarea rows={3} required={field.required} placeholder={field.placeholder} value={value} onChange={(event) => onChange(event.target.value)} />
        : field.kind === 'checkbox'
          ? <select value={value} onChange={(event) => onChange(event.target.value)}><option value="">Leave unchanged</option><option value="true">Yes</option><option value="false">No</option></select>
          : <input
            type={field.kind === 'datetime' ? 'datetime-local' : field.kind === 'date' ? 'date' : field.kind === 'number' ? 'number' : field.kind === 'password' ? 'password' : 'text'}
            required={field.required}
            min={field.kind === 'number' ? '0' : undefined}
            step={field.kind === 'number' ? '0.01' : undefined}
            placeholder={field.placeholder}
            value={value}
            onChange={(event) => onChange(event.target.value)}
          />}
    {helpText && <small className="field-help">{helpText}</small>}
  </label>
}

export default function ApiResourcePage({ spec, session }: WorkspacePageProps & { spec: PageSpec }) {
  const [data, setData] = useState<unknown>(null)
  const [dataTitle, setDataTitle] = useState(spec.dataTitle || spec.title)
  const [loading, setLoading] = useState(Boolean(spec.endpoint))
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [operationErrors, setOperationErrors] = useState<Record<string, string>>({})
  const [pending, setPending] = useState<string | null>(null)
  const [notice, setNotice] = useState<Notice | null>(null)
  const [lookupRevision, setLookupRevision] = useState(0)

  const load = useCallback(async () => {
    if (!spec.endpoint) return
    setLoading(true)
    setError('')
    setDataTitle(spec.dataTitle || spec.title)
    try {
      setData(await apiRequest(spec.endpoint))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'We could not load this information. Please try again.')
    } finally {
      setLoading(false)
    }
  }, [spec.dataTitle, spec.endpoint, spec.title])

  useEffect(() => {
    const timer = window.setTimeout(() => void load(), 0)
    return () => window.clearTimeout(timer)
  }, [load, refreshKey])

  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(null), 3500)
    return () => window.clearTimeout(timer)
  }, [notice])

  async function runOperation(operation: Operation, values: Record<string, string>) {
    const operationKey = `${operation.label}:${operation.path}`
    setPending(operationKey)
    setNotice(null)
    setOperationErrors((current) => ({ ...current, [operationKey]: '' }))
    try {
      const [pathname, rawQuery = ''] = operation.path.split('?')
      let path = pathname
      const query = new URLSearchParams(rawQuery)
      const body: Record<string, unknown> = {}
      for (const field of operation.fields || []) {
        const raw = values[field.key]?.trim() || ''
        if (raw === UNSELECTED_REFERENCE) {
          throw new Error(`Choose a matching ${fieldLabel(field).toLowerCase()} from the suggestions or clear the search.`)
        }
        if (field.required && !raw) throw new Error(`Please complete ${fieldLabel(field).toLowerCase()}.`)
        if (field.scope === 'query') {
          if (raw) query.set(field.key, raw)
          else query.delete(field.key)
          continue
        }
        if (field.scope === 'path') {
          path = path.replace(`{${field.key}}`, encodeURIComponent(raw))
          continue
        }
        if (field.scope === 'confirm') {
          if (field.key === 'confirm_deactivate' && raw !== 'DEACTIVATE') {
            throw new Error('Please type DEACTIVATE exactly to continue.')
          }
          continue
        }
        if (field.scope === 'lookup') continue
        if (!raw) continue
        if (field.kind === 'seatRows') {
          const rows = seatRows(raw)
          if (!rows.length || rows.some((row) => (
            !row.row_label.trim()
            || !row.seat_numbers.split(',').some((seat) => seat.trim())
          ))) {
            throw new Error('Add a row label and at least one seat number for each row.')
          }
          body[field.key] = rows.map((row) => ({
            row_label: row.row_label.trim(),
            seat_numbers: row.seat_numbers.split(',').map((seat) => seat.trim()).filter(Boolean),
            seat_type: row.seat_type,
            is_accessible: row.is_accessible,
          }))
        } else if (field.kind === 'number') {
          const number = Number(raw)
          if (!Number.isFinite(number)) throw new Error(`${fieldLabel(field)} must be a number.`)
          body[field.key] = number
        } else if (field.kind === 'checkbox') {
          body[field.key] = raw === 'true'
        } else {
          body[field.key] = raw
        }
      }
      const queryString = query.toString()
      if (queryString) path += `?${queryString}`
      if (path === '/auth/deactivate/') body.refresh = session.refresh
      if (/\{[^}]+\}/.test(path)) throw new Error('Please select a matching record before continuing.')
      if (operation.danger && !window.confirm(`Are you sure you want to ${operation.label.toLowerCase()}? You may not be able to undo this change.`)) {
        setPending(null)
        return
      }
      const result = await apiRequest<unknown>(path, {
        method: operation.method,
        ...(operation.method !== 'GET' && operation.method !== 'DELETE' ? { body } : {}),
      })
      if (operation.method === 'GET' || operation.resultOnly) {
        setData(result)
        setDataTitle(operation.label)
        setNotice({ tone: 'info', message: resultMessage(operation) })
      } else {
        setNotice({ tone: 'success', message: successMessage(operation, values) })
        if (spec.endpoint) {
          await load()
          setLookupRevision((current) => current + 1)
        }
      }
    } catch (requestError) {
      const message = requestError instanceof Error ? requestError.message : 'We could not complete that action. Please try again.'
      setOperationErrors((current) => ({ ...current, [operationKey]: message }))
    } finally {
      setPending(null)
    }
  }

  const hasData = Boolean(spec.endpoint) || data !== null || Boolean(error)

  return (
    <div className="workspace-content">
      <div className="workspace-page-heading">
        <div><span className="workspace-overline">YOUR WORKSPACE</span><h1>{spec.title}</h1><p>{spec.description}</p></div>
        {spec.endpoint && <button className="workspace-button secondary" onClick={() => {
          setRefreshKey((value) => value + 1)
          setLookupRevision((current) => current + 1)
        }} disabled={loading}><RefreshCw size={15} className={loading ? 'spin' : ''} /> Refresh list</button>}
      </div>
      {notice && <div className={`workspace-notice ${notice.tone}`} role="status" aria-live="polite">
        {notice.tone === 'success' ? <CheckCircle2 size={19} /> : <Info size={19} />}
        <span>{notice.message}</span>
        <button aria-label="Dismiss message" onClick={() => setNotice(null)}><X size={17} /></button>
      </div>}
      {hasData && <section className="workspace-panel">
        <div className="workspace-panel-heading data-heading">
          <div><span className="workspace-overline">YOUR INFORMATION</span><h2>{dataTitle}</h2></div>
          <span className="record-count">{loading ? 'Loading…' : `${resourceRows(data).length} found`}</span>
        </div>
        {error && <div className="workspace-alert error" role="alert">{error}</div>}
        {loading ? <div className="workspace-loading"><LoaderCircle size={19} className="spin" /> Loading your information…</div> : data !== null && <RecordList data={data} title={dataTitle} />}
      </section>}
      {!!spec.operations?.length && <section className="workspace-actions-section">
        <div className="workspace-panel-heading action-heading"><div><span className="workspace-overline">ACTIONS</span><h2>What would you like to do?</h2></div></div>
        <div className="operation-grid">{spec.operations.map((operation) => {
          const operationKey = `${operation.label}:${operation.path}`
          return <OperationCard
            key={operationKey}
            operation={operation}
            role={session.user.role as WorkspaceRole}
            currentData={data}
            revision={lookupRevision}
            pending={pending === operationKey}
            error={operationErrors[operationKey]}
            onSubmit={(values) => void runOperation(operation, values)}
          />
        })}</div>
      </section>}
    </div>
  )
}

function OperationCard({
  operation,
  role,
  currentData,
  revision,
  pending,
  error,
  onSubmit,
}: {
  operation: Operation
  role: WorkspaceRole
  currentData: unknown
  revision: number
  pending: boolean
  error: string
  onSubmit: (values: Record<string, string>) => void
}) {
  const [values, setValues] = useState<Record<string, string>>(() => Object.fromEntries(
    (operation.fields || []).map((field) => [field.key, field.defaultValue || (field.kind === 'seatRows' ? '[]' : '')]),
  ))
  const [open, setOpen] = useState(false)

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onSubmit(values)
  }

  function updateField(field: FieldSpec, value: string) {
    setValues((current) => {
      const next = { ...current, [field.key]: value }
      for (const candidate of operation.fields || []) {
        const dependency = referenceLookupForField(candidate, role, operation)?.dependsOn
        if (dependency === field.key) next[candidate.key] = ''
      }
      return next
    })
  }

  const isReadAction = operation.method === 'GET' || operation.resultOnly

  return (
    <details className={`operation-card ${operation.danger ? 'danger-card' : ''}`} open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary>
        <span className={`operation-icon ${operation.danger ? 'danger' : ''}`}>{operation.danger ? <AlertTriangle size={17} /> : isReadAction ? <Search size={17} /> : <ArrowRight size={17} />}</span>
        <span className="operation-summary-text"><strong>{operation.label}</strong>{operation.description && <small>{operation.description}</small>}</span>
        <ChevronDown size={17} className="operation-chevron" />
      </summary>
      {open && <div className="operation-content">
        <form className="operation-form" onSubmit={submit}>
          {operation.fields?.length ? <div className="operation-fields">{operation.fields.map((field) => (
            <FieldInput
              key={`${field.key}:${revision}:${referenceLookupForField(field, role, operation)?.dependsOn ? values[referenceLookupForField(field, role, operation)!.dependsOn!] : ''}`}
              field={field}
              operation={operation}
              role={role}
              values={values}
              value={values[field.key] || ''}
              currentData={currentData}
              onChange={(value) => updateField(field, value)}
            />
          ))}</div> : <p className="operation-description">Continue to {operation.label.toLowerCase()}.</p>}
          {error && <p className="operation-error" role="alert">{error}</p>}
          <button className={`workspace-button ${operation.danger ? 'danger-button' : 'primary'}`} type="submit" disabled={pending}>
            {pending ? <LoaderCircle size={16} className="spin" /> : <Check size={16} />}
            {pending ? 'Please wait…' : submitLabel(operation)}
          </button>
        </form>
      </div>}
    </details>
  )
}
