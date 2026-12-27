import {
  Activity,
  BadgeDollarSign,
  CalendarDays,
  ClipboardCheck,
  Clock3,
  Coins,
  CreditCard,
  FileClock,
  LayoutDashboard,
  MapPin,
  Search,
  ShieldCheck,
  Tag,
  Ticket,
  Users,
  type LucideIcon,
} from 'lucide-react'
import type { WorkspaceRole } from './types'

export type WorkspaceNavItem = {
  key: string
  label: string
  icon: LucideIcon
}

const adminNav: WorkspaceNavItem[] = [
  { key: 'overview', label: 'Overview', icon: LayoutDashboard },
  { key: 'users', label: 'User accounts', icon: Users },
  { key: 'event-categories', label: 'Event categories', icon: Tag },
  { key: 'events', label: 'Events', icon: CalendarDays },
  { key: 'bookings', label: 'Bookings', icon: Ticket },
  { key: 'payments', label: 'Payments', icon: CreditCard },
  { key: 'refunds', label: 'Refunds', icon: Coins },
  { key: 'venues', label: 'Venues & seating', icon: MapPin },
  { key: 'reports', label: 'Reports', icon: Activity },
  { key: 'audit', label: 'Activity history', icon: FileClock },
]

const organiserNav: WorkspaceNavItem[] = [
  { key: 'overview', label: 'Overview', icon: LayoutDashboard },
  { key: 'events', label: 'My events', icon: CalendarDays },
  { key: 'venues', label: 'Venues & seating', icon: MapPin },
  { key: 'coupons', label: 'Promotions', icon: BadgeDollarSign },
  { key: 'reports', label: 'Reports', icon: Activity },
]

const staffNav: WorkspaceNavItem[] = [
  { key: 'overview', label: 'Overview', icon: LayoutDashboard },
  { key: 'events', label: 'Assigned events', icon: CalendarDays },
  { key: 'lookup', label: 'Booking lookup', icon: Search },
  { key: 'verify', label: 'Verify ticket', icon: ShieldCheck },
  { key: 'checkin', label: 'Guest check-in', icon: ClipboardCheck },
]

const customerNav: WorkspaceNavItem[] = [
  { key: 'overview', label: 'Overview', icon: LayoutDashboard },
  { key: 'recommendations', label: 'Recommended', icon: CalendarDays },
  { key: 'reservations', label: 'Reservations', icon: Clock3 },
  { key: 'bookings', label: 'Bookings & tickets', icon: Ticket },
  { key: 'payments', label: 'Payments', icon: CreditCard },
  { key: 'refunds', label: 'Refunds', icon: Coins },
  { key: 'notifications', label: 'Notifications', icon: Activity },
  { key: 'profile', label: 'Profile & security', icon: ShieldCheck },
]

export function getRoleBasePath(role: WorkspaceRole) {
  switch (role) {
    case 'ADMIN':
    case 'ADMINISTRATOR':
      return '/admin'
    case 'ORGANISER':
      return '/organiser'
    case 'BOOKING_STAFF':
      return '/staff'
    default:
      return '/account'
  }
}

export function getRoleNavigation(role: WorkspaceRole) {
  switch (role) {
    case 'ADMIN':
    case 'ADMINISTRATOR':
      return adminNav
    case 'ORGANISER':
      return organiserNav
    case 'BOOKING_STAFF':
      return staffNav
    default:
      return customerNav
  }
}

export function roleName(role: WorkspaceRole) {
  switch (role) {
    case 'ADMIN':
    case 'ADMINISTRATOR':
      return 'Administrator'
    case 'ORGANISER':
      return 'Event organiser'
    case 'BOOKING_STAFF':
      return 'Booking staff'
    default:
      return 'Customer'
  }
}
