import type { Session } from '../../../api'

export type FieldKind = 'text' | 'number' | 'textarea' | 'seatRows' | 'datetime' | 'date' | 'select' | 'password' | 'checkbox'

export type ReferenceLookup = {
  endpoint?: string
  dependsOn?: string
  itemsKey?: string
  childItemsKey?: string
  idKey?: string
  labelKeys?: string[]
  searchKeys?: string[]
  endpointByValue?: Record<string, string>
  useCurrentData?: boolean
}

export type FieldSpec = {
  key: string
  label: string
  kind?: FieldKind
  required?: boolean
  placeholder?: string
  options?: string[]
  scope?: 'path' | 'query' | 'body' | 'confirm' | 'lookup'
  defaultValue?: string
  helpText?: string
  lookup?: ReferenceLookup
}

export type Operation = {
  label: string
  method: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  path: string
  description?: string
  fields?: FieldSpec[]
  danger?: boolean
  resultOnly?: boolean
}

export type PageSpec = {
  title: string
  description: string
  dataTitle?: string
  endpoint?: string
  operations?: Operation[]
}

export type WorkspaceRole = 'ADMIN' | 'ADMINISTRATOR' | 'ORGANISER' | 'BOOKING_STAFF' | 'CUSTOMER'

export type WorkspacePageProps = {
  session: Session
}
