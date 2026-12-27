import { useId, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { LoaderCircle, Search } from 'lucide-react'
import { apiRequest } from '../../../../api'
import { resourceRows } from '../formatters'
import { referenceLookupForField, UNSELECTED_REFERENCE } from '../referenceLookups'
import type { FieldSpec, Operation, ReferenceLookup, WorkspaceRole } from '../types'

type ReferenceSearchFieldProps = {
  field: FieldSpec
  operation: Operation
  role: WorkspaceRole
  values: Record<string, string>
  value: string
  currentData: unknown
  onChange: (value: string) => void
}

function resolveEndpoint(lookup: ReferenceLookup, values: Record<string, string>) {
  if (lookup.useCurrentData) return ''

  const selectedValue = lookup.dependsOn ? values[lookup.dependsOn]?.trim() : ''
  if (selectedValue === UNSELECTED_REFERENCE) return ''
  const endpoint = lookup.endpointByValue
    ? lookup.endpointByValue[selectedValue.toUpperCase()]
    : lookup.endpoint
  if (!endpoint) return ''

  const resolved = endpoint.replace(/\{([^}]+)\}/g, (_, key: string) => (
    encodeURIComponent(values[key]?.trim() === UNSELECTED_REFERENCE ? '' : values[key]?.trim() || '')
  ))
  return /\{[^}]+\}/.test(resolved) || (lookup.dependsOn && !selectedValue) ? '' : resolved
}

function extractRows(data: unknown, lookup: ReferenceLookup): Record<string, unknown>[] {
  let rows: Record<string, unknown>[]
  if (lookup.itemsKey && data && typeof data === 'object' && !Array.isArray(data)) {
    const items = (data as Record<string, unknown>)[lookup.itemsKey]
    rows = Array.isArray(items)
      ? items.filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object')
      : []
  } else {
    rows = resourceRows(data)
  }

  const childItemsKey = lookup.childItemsKey
  if (!childItemsKey) return rows
  return rows.flatMap((parent) => {
    const children = parent[childItemsKey]
    if (!Array.isArray(children)) return []
    return children
      .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object')
      .map((item) => ({
        ...item,
        section_name: parent.name,
        section_type: parent.section_type,
      }))
  })
}

function scalarValues(record: Record<string, unknown>): string[] {
  return Object.entries(record).flatMap(([key, value]) => {
    if (/password|token|secret/i.test(key)) return []
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      return scalarValues(value as Record<string, unknown>)
    }
    if (value === null || value === undefined || Array.isArray(value)) return []
    return [String(value)]
  })
}

function optionTitle(record: Record<string, unknown>, lookup: ReferenceLookup) {
  if (lookup.labelKeys?.includes('row_label')) {
    const seat = [record.section_name, record.section, record.row_label && `Row ${record.row_label}`, record.seat_number && `Seat ${record.seat_number}`]
      .filter((part): part is string => typeof part === 'string' && Boolean(part))
    if (seat.length) return seat.join(' · ')
  }
  const fullName = [record.first_name, record.last_name]
    .filter((part): part is string => typeof part === 'string' && Boolean(part.trim()))
    .join(' ')
  if (fullName && lookup.labelKeys?.includes('first_name')) return fullName

  for (const key of lookup.labelKeys || ['title', 'name', 'booking_reference', 'reservation_reference', 'code', 'username', 'email']) {
    const value = record[key]
    if (typeof value === 'string' && value.trim()) return value
  }
  return 'Matching record'
}

function titleFields(record: Record<string, unknown>, lookup: ReferenceLookup) {
  if (lookup.labelKeys?.includes('row_label')) return ['section_name', 'section', 'row_label', 'seat_number']
  if (lookup.labelKeys?.includes('first_name')) return ['first_name', 'last_name']
  const keys = lookup.labelKeys || ['title', 'name', 'booking_reference', 'reservation_reference', 'code', 'username', 'email']
  const primary = keys.find((key) => typeof record[key] === 'string' && Boolean(String(record[key]).trim()))
  return primary ? [primary] : []
}

function optionDetails(record: Record<string, unknown>, lookup: ReferenceLookup, idKey: string) {
  const keys = [
    'email',
    'username',
    'city',
    'event_title',
    'booking_reference',
    'reservation_reference',
    'transaction_reference',
    'code',
    'status',
    'role',
    ...(lookup.searchKeys || []),
  ]
  const visibleTitleFields = titleFields(record, lookup)
  const uniqueKeys = [...new Set(keys)].filter((key) => (
    key !== idKey
    && key !== 'first_name'
    && key !== 'last_name'
    && !visibleTitleFields.includes(key)
  ))
  const details = uniqueKeys
    .map((key) => record[key])
    .filter((value): value is string | number => (typeof value === 'string' || typeof value === 'number') && Boolean(String(value).trim()))
  return [...new Set(details.map(String))].slice(0, 2).join(' · ')
}

export default function ReferenceSearchField({
  field,
  operation,
  role,
  values,
  value,
  currentData,
  onChange,
}: ReferenceSearchFieldProps) {
  const lookup = useMemo(() => referenceLookupForField(field, role, operation), [field, operation, role])
  const endpoint = lookup ? resolveEndpoint(lookup, values) : ''
  const [query, setQuery] = useState('')
  const [records, setRecords] = useState<Record<string, unknown>[]>([])
  const [loadedEndpoint, setLoadedEndpoint] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [isOpen, setIsOpen] = useState(false)
  const [activeIndex, setActiveIndex] = useState(0)
  const inFlightEndpoint = useRef('')
  const listId = useId()

  const sourceRecords = lookup?.useCurrentData
    ? extractRows(currentData, lookup).filter((record) => (
      !lookup.dependsOn
      || !values[lookup.dependsOn]
      || String(record[lookup.dependsOn]).toUpperCase() === values[lookup.dependsOn].toUpperCase()
    ))
    : loadedEndpoint === endpoint ? records : []
  const idKey = lookup?.idKey || 'id'
  const normalizedQuery = query.trim().toLocaleLowerCase()
  const filteredRecords = sourceRecords.filter((record) => {
    if (!normalizedQuery) return true
    const searchable = (lookup?.searchKeys?.length
      ? lookup.searchKeys.flatMap((key) => {
        const value = record[key]
        if (value && typeof value === 'object' && !Array.isArray(value)) {
          return scalarValues(value as Record<string, unknown>)
        }
        return value === null || value === undefined ? [] : [String(value)]
      })
      : scalarValues(record)).join(' ').toLocaleLowerCase()
    return normalizedQuery.split(/\s+/).every((word) => searchable.includes(word))
  }).slice(0, 8)

  async function loadOptions() {
    if (!lookup || lookup.useCurrentData || !endpoint || loadedEndpoint === endpoint || inFlightEndpoint.current === endpoint) return
    inFlightEndpoint.current = endpoint
    setLoading(true)
    setError('')
    try {
      const response = await apiRequest<unknown>(endpoint)
      setRecords(extractRows(response, lookup))
      setLoadedEndpoint(endpoint)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'We could not load matching records.')
    } finally {
      if (inFlightEndpoint.current === endpoint) {
        inFlightEndpoint.current = ''
        setLoading(false)
      }
    }
  }

  function selectRecord(record: Record<string, unknown>) {
    if (!lookup) return
    const id = record[idKey]
    if (id === null || id === undefined) return
    const reference = String(id)
    setQuery(`${optionTitle(record, lookup)} · Ref ${reference}`)
    onChange(reference)
    setIsOpen(false)
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown' && filteredRecords.length) {
      event.preventDefault()
      setIsOpen(true)
      setActiveIndex((index) => (index + 1) % filteredRecords.length)
    } else if (event.key === 'ArrowUp' && filteredRecords.length) {
      event.preventDefault()
      setActiveIndex((index) => (index - 1 + filteredRecords.length) % filteredRecords.length)
    } else if (event.key === 'Enter' && isOpen && filteredRecords[activeIndex]) {
      event.preventDefault()
      selectRecord(filteredRecords[activeIndex])
    } else if (event.key === 'Escape') {
      setIsOpen(false)
    }
  }

  const dependencyValue = lookup?.dependsOn ? values[lookup.dependsOn]?.trim() : ''
  const dependencyReady = !lookup?.dependsOn || Boolean(dependencyValue && dependencyValue !== UNSELECTED_REFERENCE)
  const placeholder = field.placeholder || 'Search by name, email or reference'

  return (
    <div className="reference-search">
      <div className="reference-search-control">
        <Search size={15} aria-hidden="true" />
        <input
          type="text"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={isOpen}
          aria-controls={listId}
          aria-activedescendant={isOpen && filteredRecords[activeIndex] ? `${listId}-${activeIndex}` : undefined}
          aria-label={field.label}
          autoComplete="off"
          required={field.required}
          placeholder={placeholder}
          value={query || (value ? `Ref ${value}` : '')}
          onFocus={() => {
            setIsOpen(true)
            void loadOptions()
          }}
          onChange={(event) => {
            setQuery(event.target.value)
            onChange(event.target.value.trim() ? UNSELECTED_REFERENCE : '')
            setActiveIndex(0)
            setIsOpen(true)
            void loadOptions()
          }}
          onBlur={() => setIsOpen(false)}
          onKeyDown={handleKeyDown}
        />
        {loading && <LoaderCircle size={15} className="spin" aria-label="Loading records" />}
      </div>
      {isOpen && <div className="reference-search-menu" id={listId} role="listbox">
        {!dependencyReady
          ? <p className="reference-search-message">Choose {lookup?.dependsOn?.replace(/_id$/, '') || 'a record'} first.</p>
          : error
            ? <p className="reference-search-message error">{error}</p>
            : loading && !sourceRecords.length
              ? <p className="reference-search-message">Looking for matching records…</p>
              : filteredRecords.length
                ? filteredRecords.map((record, index) => {
                  if (!lookup) return null
                  const id = record[idKey]
                  const title = optionTitle(record, lookup)
                  return <button
                    key={`${String(id)}-${index}`}
                    id={`${listId}-${index}`}
                    type="button"
                    role="option"
                    aria-selected={activeIndex === index}
                    className={activeIndex === index ? 'active' : ''}
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => selectRecord(record)}
                  >
                    <span className="reference-option-copy">
                      <strong>{title}</strong>
                      {optionDetails(record, lookup, idKey) && <small>{optionDetails(record, lookup, idKey)}</small>}
                    </span>
                    <span className="reference-option-id">Ref {String(id ?? '—')}</span>
                  </button>
                })
                : <p className="reference-search-message">
                  {normalizedQuery ? 'No matching records found.' : 'No records are available to choose.'}
                </p>}
      </div>}
      {field.helpText && <small className="field-help">{field.helpText}</small>}
    </div>
  )
}
