import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  ArrowUpRight,
  CalendarDays,
  Check,
  CheckCircle2,
  Clock3,
  Heart,
  LoaderCircle,
  LockKeyhole,
  LogOut,
  MapPin,
  Menu,
  Search,
  ShieldCheck,
  Sparkles,
  Ticket,
  X,
} from 'lucide-react'
import {
  apiRequest,
  clearSession,
  getSession,
  saveSession,
  type Session,
} from '../../../api'
import PaginationControls from '../../../shared/components/PaginationControls'
import AuthDialog from '../../auth/components/AuthDialog'
import type { AuthResponse, User } from '../../auth/types'
import TicketsPage from '../../bookings/pages/TicketsPage'
import type { Booking, TicketItem } from '../../bookings/types'
import EventCard from '../../events/components/EventCard'
import type { EventCategory, EventDetail, EventSeat, EventSummary } from '../../events/types'
import type { Quote, Reservation } from '../../reservations/types'
import { dateParts, money } from '../../../shared/formatters'
import RoleWorkspace from '../../workspace/RoleWorkspace'
import { getRoleBasePath } from '../../workspace/shared/navigation'
import type { WorkspaceRole } from '../../workspace/shared/types'
import '../storefront.css'

type Page = 'discover' | 'bookings' | 'workspace'
type AuthMode = 'login' | 'register'

const fallbackImages = [
  'https://images.unsplash.com/photo-1501386761578-eac5c94b800a?auto=format&fit=crop&w=1200&q=85',
  'https://images.unsplash.com/photo-1514525253161-7a46d19cd819?auto=format&fit=crop&w=1200&q=85',
  'https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=1200&q=85',
  'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&w=1200&q=85',
]
const defaultCurrency = import.meta.env.VITE_TICKET_CURRENCY || 'USD'

function initials(user: User) {
  const firstInitial = user.first_name?.trim().charAt(0) || ''
  const lastInitial = user.last_name?.trim().charAt(0) || ''
  return `${firstInitial}${lastInitial}`.toUpperCase() || user.email.charAt(0).toUpperCase()
}

function App() {
  const location = useLocation()
  const routeNavigate = useNavigate()
  const [session, setSession] = useState<Session | null>(() => getSession())
  const page: Page = location.pathname === '/tickets'
    ? 'bookings'
    : location.pathname === '/account' || location.pathname.startsWith('/account/')
      ? 'workspace'
      : 'discover'
  const authMode: AuthMode | null = location.pathname === '/login'
    ? 'login'
    : location.pathname === '/register'
      ? 'register'
      : null
  const [events, setEvents] = useState<EventSummary[]>([])
  const [eventsPage, setEventsPage] = useState(1)
  const [eventsPageSize, setEventsPageSize] = useState(8)
  const [categories, setCategories] = useState<EventCategory[]>([])
  const [eventsLoading, setEventsLoading] = useState(true)
  const [eventsError, setEventsError] = useState('')
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [cityFilter, setCityFilter] = useState('')
  const [cityInput, setCityInput] = useState('')
  const [activeEvent, setActiveEvent] = useState<EventSummary | null>(null)
  const [seats, setSeats] = useState<EventSeat[]>([])
  const [seatsLoading, setSeatsLoading] = useState(false)
  const [selectedSeats, setSelectedSeats] = useState<number[]>([])
  const [reservation, setReservation] = useState<Reservation | null>(null)
  const [quote, setQuote] = useState<Quote | null>(null)
  const [coupon, setCoupon] = useState('')
  const [checkoutError, setCheckoutError] = useState('')
  const [checkoutLoading, setCheckoutLoading] = useState(false)
  const [paymentMethod, setPaymentMethod] = useState('CARD')
  const [completedBooking, setCompletedBooking] = useState<Booking | null>(null)
  const [showPaymentToast, setShowPaymentToast] = useState(false)
  const [issuedTickets, setIssuedTickets] = useState<TicketItem[]>([])
  const [authError, setAuthError] = useState('')
  const [authLoading, setAuthLoading] = useState(false)
  const [bookings, setBookings] = useState<Booking[]>([])
  const [bookingsLoading, setBookingsLoading] = useState(false)
  const [bookingsError, setBookingsError] = useState('')
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [savedEvents, setSavedEvents] = useState<number[]>([])

  const loadEvents = useCallback(async () => {
    setEventsPage(1)
    setEventsLoading(true)
    setEventsError('')
    const params = new URLSearchParams()
    if (search.trim()) params.set('title', search.trim())
    if (categoryFilter) params.set('category', categoryFilter)
    if (cityFilter.trim()) params.set('city', cityFilter.trim())
    const query = params.size ? `?${params.toString()}` : ''
    try {
      const [eventRows, categoryRows] = await Promise.all([
        apiRequest<EventSummary[]>(`/events/${query}`),
        apiRequest<EventCategory[]>('/event-categories/'),
      ])
      setEvents(eventRows)
      setCategories(categoryRows)
    } catch (error) {
      setEventsError(error instanceof Error ? error.message : 'Events could not be loaded.')
      setEvents([])
    } finally {
      setEventsLoading(false)
    }
  }, [search, categoryFilter, cityFilter])

  useEffect(() => {
    const timer = window.setTimeout(() => void loadEvents(), 0)
    return () => window.clearTimeout(timer)
  }, [loadEvents])

  useEffect(() => {
    if (!showPaymentToast) return
    const timer = window.setTimeout(() => setShowPaymentToast(false), 3500)
    return () => window.clearTimeout(timer)
  }, [showPaymentToast])

  async function openEvent(event: EventSummary) {
    setActiveEvent(event)
    setSeats([])
    setSelectedSeats([])
    setReservation(null)
    setQuote(null)
    setCoupon('')
    setCompletedBooking(null)
    setShowPaymentToast(false)
    setIssuedTickets([])
    setCheckoutError('')
    setSeatsLoading(true)
    try {
      const [detail, seatRows] = await Promise.all([
        apiRequest<EventDetail>(`/events/${event.id}/`),
        apiRequest<EventSeat[]>(`/events/${event.id}/seats/`),
      ])
      setActiveEvent(detail)
      setSeats(seatRows)
    } catch (error) {
      setCheckoutError(error instanceof Error ? error.message : 'Event details could not be loaded.')
    } finally {
      setSeatsLoading(false)
    }
  }

  function closeEvent() {
    if (checkoutLoading) return
    const heldReservation = reservation
    if (heldReservation && !completedBooking) {
      void apiRequest<void>(`/reservations/${heldReservation.id}/`, { method: 'DELETE' }).catch((error) => {
        console.warn('Could not release the seat hold; it will expire automatically.', error)
      })
    }
    setActiveEvent(null)
    setSelectedSeats([])
    setReservation(null)
    setQuote(null)
  }

  const loadBookings = useCallback(async () => {
    if (!session) {
      routeNavigate('/login')
      return
    }
    setBookingsLoading(true)
    setBookingsError('')
    try {
      setBookings(await apiRequest<Booking[]>('/bookings/'))
    } catch (error) {
      setBookingsError(error instanceof Error ? error.message : 'Bookings could not be loaded.')
    } finally {
      setBookingsLoading(false)
    }
  }, [routeNavigate, session])

  useEffect(() => {
    if (page !== 'bookings' || !session) return
    const timer = window.setTimeout(() => void loadBookings(), 0)
    return () => window.clearTimeout(timer)
  }, [loadBookings, page, session])

  function navigate(nextPage: Page) {
    setMobileMenuOpen(false)
    if (nextPage === 'discover') routeNavigate('/')
    if (nextPage === 'bookings') routeNavigate(session ? '/tickets' : '/login')
    if (nextPage === 'workspace' && session) {
      const role = session.user.role.toUpperCase() as WorkspaceRole
      routeNavigate(`${getRoleBasePath(role)}/overview`)
    }
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setEventsPage(1)
    setSearch(searchInput)
    setCityFilter(cityInput)
    document.getElementById('events')?.scrollIntoView({ behavior: 'smooth' })
  }

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setAuthError('')
    setAuthLoading(true)
    const form = new FormData(event.currentTarget)
    const email = String(form.get('email') ?? '').trim()
    const password = String(form.get('password') ?? '')
    try {
      if (authMode === 'register') {
        await apiRequest('/auth/register/', {
          method: 'POST',
          body: {
            username: String(form.get('username') ?? '').trim(),
            email,
            first_name: String(form.get('first_name') ?? '').trim(),
            last_name: String(form.get('last_name') ?? '').trim(),
            password,
            password_confirm: String(form.get('password_confirm') ?? ''),
          },
          authenticated: false,
        })
      }
      const result = await apiRequest<AuthResponse>('/auth/login/', {
        method: 'POST',
        body: { email, password },
        authenticated: false,
      })
      const nextSession = { access: result.access, refresh: result.refresh, user: result.user }
      saveSession(nextSession)
      setSession(nextSession)
      setAuthError('')
      if (result.user.role.toUpperCase() !== 'CUSTOMER') {
        const role = result.user.role.toUpperCase() as WorkspaceRole
        routeNavigate(`${getRoleBasePath(role)}/overview`)
      } else if (page === 'bookings') {
        routeNavigate('/tickets')
      } else {
        routeNavigate('/')
      }
    } catch (error) {
      setAuthError(error instanceof Error ? error.message : 'Sign in failed. Please try again.')
    } finally {
      setAuthLoading(false)
    }
  }

  async function logout() {
    const current = session
    if (current) {
      try {
        await apiRequest('/auth/logout/', {
          method: 'POST',
          body: { refresh: current.refresh },
        })
      } catch (error) {
        console.warn('Server logout failed; clearing the local session.', error)
      }
    }
    clearSession()
    setSession(null)
    setBookings([])
    routeNavigate('/')
  }

  function toggleSeat(seatId: number) {
    if (reservation) return
    setSelectedSeats((current) => {
      if (current.includes(seatId)) return current.filter((id) => id !== seatId)
      if (current.length >= 8) {
        setCheckoutError('You can reserve up to 8 seats at a time.')
        return current
      }
      setCheckoutError('')
      return [...current, seatId]
    })
  }

  async function reserveSeats() {
    if (!session) {
      routeNavigate('/login')
      setCheckoutError('Sign in to reserve your seats.')
      return
    }
    if (!selectedSeats.length || !activeEvent) return
    setCheckoutLoading(true)
    setCheckoutError('')
    try {
      const held = await apiRequest<Reservation>('/reservations/', {
        method: 'POST',
        body: { event_seat_ids: selectedSeats },
      })
      setReservation(held)
      const price = await apiRequest<Quote>(`/reservations/${held.id}/price-quote/`, {
        method: 'POST',
        body: coupon.trim() ? { coupon_code: coupon.trim() } : {},
      })
      setQuote(price)
    } catch (error) {
      setCheckoutError(error instanceof Error ? error.message : 'We could not reserve those seats.')
    } finally {
      setCheckoutLoading(false)
    }
  }

  async function refreshQuote() {
    if (!reservation) return
    setCheckoutLoading(true)
    setCheckoutError('')
    try {
      setQuote(
        await apiRequest<Quote>(`/reservations/${reservation.id}/price-quote/`, {
          method: 'POST',
          body: coupon.trim() ? { coupon_code: coupon.trim() } : {},
        }),
      )
    } catch (error) {
      setCheckoutError(error instanceof Error ? error.message : 'We could not update your quote.')
    } finally {
      setCheckoutLoading(false)
    }
  }

  async function completeCheckout() {
    if (!reservation || !quote) return
    setCheckoutLoading(true)
    setCheckoutError('')
    try {
      const booking = await apiRequest<Booking>('/bookings/', {
        method: 'POST',
        body: {
          reservation_id: reservation.id,
          ...(coupon.trim() ? { coupon_code: coupon.trim() } : {}),
        },
      })
      if (Number(booking.final_amount) > 0) {
        await apiRequest('/payments/', {
          method: 'POST',
          body: { booking_id: booking.id, payment_method: paymentMethod },
          headers: { 'Idempotency-Key': crypto.randomUUID() },
        })
      }
      setCompletedBooking(booking)
      setShowPaymentToast(true)
      const [freshBooking, tickets] = await Promise.all([
        apiRequest<Booking>(`/bookings/${booking.id}/`),
        apiRequest<TicketItem[]>(`/bookings/${booking.id}/tickets/`),
      ])
      setCompletedBooking(freshBooking)
      setIssuedTickets(tickets)
      setBookings((current) => [freshBooking, ...current.filter((item) => item.id !== freshBooking.id)])
    } catch (error) {
      setCheckoutError(error instanceof Error ? error.message : 'Payment could not be completed.')
    } finally {
      setCheckoutLoading(false)
    }
  }

  const availableCount = useMemo(
    () => seats.filter((seat) => seat.status === 'AVAILABLE').length,
    [seats],
  )
  const selectedTotal = useMemo(
    () =>
      seats
        .filter((seat) => selectedSeats.includes(seat.event_seat_id))
        .reduce((total, seat) => total + Number(seat.current_price), 0),
    [seats, selectedSeats],
  )
  const seatGroups = useMemo(() => {
    const grouped = new Map<string, EventSeat[]>()
    for (const seat of seats) {
      const label = `${seat.section} · Row ${seat.row_label}`
      const group = grouped.get(label) || []
      group.push(seat)
      grouped.set(label, group)
    }
    return [...grouped.entries()]
      .map(([label, groupSeats]) => ({
        label,
        seats: groupSeats.sort((a, b) => a.seat_number.localeCompare(b.seat_number, undefined, { numeric: true })),
      }))
      .sort((a, b) => a.label.localeCompare(b.label, undefined, { numeric: true }))
  }, [seats])
  const selectedSeatNames = seats
    .filter((seat) => selectedSeats.includes(seat.event_seat_id))
    .map((seat) => `Row ${seat.row_label}, ${seat.seat_number}`)
  const eventPageCount = Math.max(1, Math.ceil(events.length / eventsPageSize))
  const currentEventsPage = Math.min(eventsPage, eventPageCount)
  const firstEventIndex = (currentEventsPage - 1) * eventsPageSize
  const visibleEvents = events.slice(firstEventIndex, currentEventsPage * eventsPageSize)

  const role = session?.user.role.toUpperCase() as WorkspaceRole | undefined
  const workspaceBase = role ? getRoleBasePath(role) : ''
  const isWorkspacePath = /^\/(admin|organiser|staff|account)(\/|$)/.test(location.pathname)
  const isPublicPath = ['/', '/tickets', '/login', '/register'].includes(location.pathname)
  if (session && authMode) return <Navigate to={role === 'CUSTOMER' ? '/' : `${workspaceBase}/overview`} replace />
  if (!isWorkspacePath && !isPublicPath) return <Navigate to="/" replace />
  if (location.pathname === '/tickets' && !session) return <Navigate to="/login" replace />
  if (isWorkspacePath && !session) return <Navigate to="/" replace />
  if (session && role !== 'CUSTOMER' && !isWorkspacePath) return <Navigate to={`${workspaceBase}/overview`} replace />
  if (session && isWorkspacePath && location.pathname !== workspaceBase && !location.pathname.startsWith(`${workspaceBase}/`)) {
    return <Navigate to={`${workspaceBase}/overview`} replace />
  }
  if (session && (session.user.role.toUpperCase() !== 'CUSTOMER' || page === 'workspace' || isWorkspacePath)) {
    return <RoleWorkspace session={session} onLogout={() => void logout()} onDiscover={() => navigate('discover')} />
  }

  return (
    <div className="app-shell">
      <div className="announcement">
        <Sparkles size={14} />
        <span>Make room for a little more wonder.</span>
        <span className="announcement-link">Find your next experience <ArrowRight size={13} /></span>
      </div>
      <header className="site-header">
        <a className="brand" href="#" onClick={(event) => { event.preventDefault(); navigate('discover') }}>
          <span className="brand-mark"><Ticket size={20} strokeWidth={2.4} /></span>
          <span>gather<span className="brand-period">.</span></span>
        </a>
        <nav className={`main-nav ${mobileMenuOpen ? 'is-open' : ''}`} aria-label="Main navigation">
          <button className={page === 'discover' ? 'nav-link active' : 'nav-link'} onClick={() => navigate('discover')}>Discover</button>
          <a className="nav-link" href="#how-it-works" onClick={() => setMobileMenuOpen(false)}>How it works</a>
          <button className={page === 'bookings' ? 'nav-link active' : 'nav-link'} onClick={() => navigate('bookings')}>My tickets</button>
          {session && <button className={page === 'workspace' ? 'nav-link active' : 'nav-link'} onClick={() => navigate('workspace')}>My account</button>}
        </nav>
        <div className="header-actions">
          {session ? (
            <>
              <button className="avatar-button" title={session.user.email} onClick={() => navigate('bookings')}>
                {initials(session.user)}
              </button>
              <button className="sign-in-button sign-out-button" onClick={() => void logout()}><LogOut size={15} /> Sign out</button>
            </>
          ) : (
            <>
              <button className="sign-in-button" onClick={() => { setAuthError(''); routeNavigate('/login') }}>Sign in</button>
              <button className="button button-dark header-cta" onClick={() => { setAuthError(''); routeNavigate('/register') }}>Create account <ArrowRight size={15} /></button>
            </>
          )}
        </div>
        <button className="mobile-menu-button" aria-label="Toggle navigation" onClick={() => setMobileMenuOpen((open) => !open)}>
          {mobileMenuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </header>

      <main>
        {page === 'discover' ? (
          <>
            <section className="hero-section">
              <div className="hero-photo" />
              <div className="hero-shade" />
              <div className="hero-content">
                <div className="eyebrow hero-eyebrow"><span className="eyebrow-dot" /> REAL LIFE, WELL SPENT</div>
                <h1>Go where the<br />good <em>happens.</em></h1>
                <p className="hero-copy">The best nights aren’t planned. They’re found.<br className="desktop-break" /> Discover the moments worth showing up for.</p>
                <form className="hero-search" onSubmit={submitSearch}>
                  <Search size={20} />
                  <input aria-label="Search events" placeholder="Try “live music” or “comedy”" value={searchInput} onChange={(event) => setSearchInput(event.target.value)} />
                  <button className="button button-orange" type="submit">Find events <ArrowRight size={16} /></button>
                </form>
                <div className="hero-footnote"><span>✳</span> Small plans. Big memories.</div>
              </div>
              <div className="hero-caption"><span>01 / 04</span><span>Live a little louder</span><ArrowUpRight size={15} /></div>
            </section>

            <section className="trust-strip" aria-label="Our promise">
              <div><ShieldCheck size={18} /><span>Real events, verified tickets</span></div>
              <span className="trust-divider" />
              <div><Heart size={17} /><span>Experiences worth sharing</span></div>
              <span className="trust-divider" />
              <div><LockKeyhole size={17} /><span>Simple, secure checkout</span></div>
            </section>

            <section className="events-section section-wrap" id="events">
              <div className="section-heading-row">
                <div>
                  <div className="eyebrow"><span className="eyebrow-dot" /> THE GOOD STUFF</div>
                  <h2>{search ? `Results for “${search}”` : 'Plans worth making'}</h2>
                  <p className="section-description">Good people, great places, and a calendar that finally looks exciting.</p>
                </div>
                <form className="filter-form" onSubmit={submitSearch}>
                  <label className="filter-search"><Search size={17} /><input aria-label="Search by name" placeholder="Search events" value={searchInput} onChange={(event) => setSearchInput(event.target.value)} /></label>
                  <select aria-label="Filter by category" value={categoryFilter} onChange={(event) => { setEventsPage(1); setCategoryFilter(event.target.value) }}>
                    <option value="">Every category</option>
                    {categories.map((category) => <option key={category.id} value={category.name}>{category.name}</option>)}
                  </select>
                  <label className="filter-city"><MapPin size={16} /><input aria-label="Filter by city" placeholder="City" value={cityInput} onChange={(event) => setCityInput(event.target.value)} /></label>
                </form>
              </div>

              {categories.length > 0 && (
                <div className="category-pills">
                  <button className={!categoryFilter ? 'category-pill selected' : 'category-pill'} onClick={() => { setEventsPage(1); setCategoryFilter('') }}>Everything</button>
                  {categories.map((category) => (
                    <button key={category.id} className={categoryFilter === category.name ? 'category-pill selected' : 'category-pill'} onClick={() => { setEventsPage(1); setCategoryFilter(category.name) }}>{category.name}</button>
                  ))}
                </div>
              )}

              {eventsError && <div className="notice error-notice"><span>{eventsError}</span><button onClick={() => void loadEvents()}>Try again</button></div>}
              {eventsLoading ? (
                <div className="event-grid">{[0, 1, 2, 3].map((item) => <div className="event-skeleton" key={item}><div /><span /><span /></div>)}</div>
              ) : events.length ? (
                <div className="event-grid">
                  {visibleEvents.map((event, index) => (
                    <EventCard
                      key={event.id}
                      event={event}
                      image={event.banner_image || fallbackImages[(firstEventIndex + index) % fallbackImages.length]}
                      saved={savedEvents.includes(event.id)}
                      onOpen={() => void openEvent(event)}
                      onSave={() => setSavedEvents((current) => current.includes(event.id) ? current.filter((id) => id !== event.id) : [...current, event.id])}
                    />
                  ))}
                </div>
              ) : !eventsError ? (
                <div className="empty-events">
                  <span className="empty-icon"><Search size={23} /></span>
                  <h3>No plans found just yet</h3>
                  <p>Try another search or clear your filters to see what’s happening.</p>
                  <button className="button button-outline" onClick={() => { setEventsPage(1); setSearch(''); setSearchInput(''); setCategoryFilter(''); setCityFilter(''); setCityInput('') }}>Clear filters</button>
                </div>
              ) : null}
              {!eventsLoading && events.length > 0 && (
                <>
                  <PaginationControls
                    total={events.length}
                    page={currentEventsPage}
                    pageSize={eventsPageSize}
                    pageSizeOptions={[8, 16, 32]}
                    onPageChange={setEventsPage}
                    onPageSizeChange={(size) => { setEventsPageSize(size); setEventsPage(1) }}
                    showRange={false}
                  />
                  <div className="browse-footer"><span>Showing {firstEventIndex + 1}–{Math.min(currentEventsPage * eventsPageSize, events.length)} of {events.length} experiences</span><span>More good things, just around the corner <ArrowRight size={14} /></span></div>
                </>
              )}
            </section>

            <section className="manifesto-section" id="how-it-works">
              <div className="manifesto-inner">
                <div className="manifesto-copy">
                  <div className="eyebrow light-eyebrow"><span className="eyebrow-dot" /> A BETTER KIND OF TICKET</div>
                  <h2>Less scrolling.<br />More <em>stories.</em></h2>
                  <p>We make finding your next favorite memory feel as good as the event itself. Discover, book, and get on with the good part.</p>
                  <button className="button button-orange" onClick={() => document.getElementById('events')?.scrollIntoView({ behavior: 'smooth' })}>Explore what’s on <ArrowRight size={16} /></button>
                </div>
                <div className="steps-list">
                  <div className="step-item"><span className="step-number">01</span><div><h3>Find your thing</h3><p>Browse real experiences happening near you.</p></div><Search size={21} /></div>
                  <div className="step-item"><span className="step-number">02</span><div><h3>Save your spot</h3><p>Pick your seats and check out in a few taps.</p></div><Ticket size={21} /></div>
                  <div className="step-item"><span className="step-number">03</span><div><h3>Show up & feel it</h3><p>Your tickets are right here when you need them.</p></div><Sparkles size={21} /></div>
                </div>
              </div>
              <div className="manifesto-doodle" aria-hidden="true">✳</div>
            </section>
          </>
        ) : page === 'bookings' ? (
          <TicketsPage
            bookings={bookings}
            loading={bookingsLoading}
            error={bookingsError}
            onRefresh={() => void loadBookings()}
            onExplore={() => navigate('discover')}
          />
        ) : (
          <RoleWorkspace session={session!} onLogout={() => void logout()} onDiscover={() => navigate('discover')} />
        )}
      </main>

      <footer className="site-footer">
        <a className="brand footer-brand" href="#" onClick={(event) => { event.preventDefault(); navigate('discover') }}><span className="brand-mark"><Ticket size={18} /></span><span>gather<span className="brand-period">.</span></span></a>
        <span>Make more of being there.</span>
        <span>© 2026 Gather Experiences</span>
      </footer>

      {showPaymentToast && <div className="payment-success-toast" role="status" aria-live="polite">
        <CheckCircle2 size={19} />
        <span>Payment successful</span>
        <button type="button" aria-label="Dismiss message" onClick={() => setShowPaymentToast(false)}><X size={17} /></button>
      </div>}

      {activeEvent && (
        <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) closeEvent() }}>
          <section className="event-modal" role="dialog" aria-modal="true" aria-labelledby="event-title">
            <button className="modal-close" aria-label="Close event details" onClick={closeEvent}><X size={20} /></button>
            {completedBooking ? (
              <div className="checkout-success" role="status" aria-live="polite">
                <span className="success-icon"><CheckCircle2 size={32} /></span>
                <div className="eyebrow"><span className="eyebrow-dot" /> BOOKING CONFIRMED</div>
                <h2>You’re going.<br /><em>And it’s going to be good.</em></h2>
                <p>Your booking for {completedBooking.event_title} is confirmed.</p>
                {checkoutError && <p className="inline-error">{checkoutError}</p>}
                <div className="confirmation-card">
                  <div><span>BOOKING REFERENCE</span><strong>{completedBooking.booking_reference}</strong></div>
                  <div><span>TICKETS</span><strong>{issuedTickets.length || selectedSeats.length} {issuedTickets.length === 1 || selectedSeats.length === 1 ? 'ticket' : 'tickets'}</strong></div>
                  <div><span>PAID</span><strong>{money(completedBooking.final_amount, quote?.currency)}</strong></div>
                </div>
                {issuedTickets.length > 0 && <div className="ticket-codes">{issuedTickets.map((ticket) => <span key={ticket.id}><Ticket size={15} /> {ticket.ticket_code}</span>)}</div>}
                <button className="button button-dark full-width" onClick={() => { setActiveEvent(null); navigate('bookings') }}>View my tickets <ArrowRight size={16} /></button>
              </div>
            ) : (
              <>
                <div className="modal-hero">
                  <img src={activeEvent.banner_image || fallbackImages[0]} alt="" onError={(event) => { event.currentTarget.src = fallbackImages[0] }} />
                  <div className="modal-hero-overlay" />
                  <span className="modal-category">{activeEvent.category.name}</span>
                  <button className="modal-close modal-close-photo" aria-label="Close event details" onClick={closeEvent}><X size={20} /></button>
                </div>
                <div className="event-modal-content">
                  <div className="event-modal-intro">
                    <div className="event-modal-title-block">
                      <div className="eyebrow"><span className="eyebrow-dot" /> AN EXPERIENCE TO REMEMBER</div>
                      <h2 id="event-title">{activeEvent.title}</h2>
                    </div>
                    <div className="event-meta-grid">
                      <div><CalendarDays size={17} /><span>{dateParts(activeEvent.start_datetime).full}<small>{dateParts(activeEvent.start_datetime).time}</small></span></div>
                      <div><MapPin size={17} /><span>{activeEvent.venue.name}<small>{activeEvent.venue.city}, {activeEvent.venue.state}</small></span></div>
                    </div>
                    {activeEvent.description && <p className="event-description">{activeEvent.description}</p>}
                  </div>
                  {completedBooking ? null : reservation && quote ? (
                    <div className="checkout-panel">
                      <div className="checkout-heading"><span className="checkout-step">02</span><div><h3>Your seats are held</h3><p><Clock3 size={14} /> Hold expires {new Date(reservation.expires_at).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}</p></div><CheckCircle2 size={20} className="green-icon" /></div>
                      <div className="held-seat-list">{reservation.seats.map((seat) => <div key={seat.event_seat_id}><span>{seat.section} · Row {seat.row_label}, Seat {seat.seat_number}</span><strong>{money(seat.price, quote.currency)}</strong></div>)}</div>
                      <div className="coupon-entry"><input value={coupon} onChange={(event) => setCoupon(event.target.value)} placeholder="Have a promo code?" disabled={checkoutLoading} /><button onClick={() => void refreshQuote()} disabled={checkoutLoading}>Apply</button></div>
                      <div className="price-breakdown">
                        <div><span>Tickets</span><span>{money(quote.subtotal, quote.currency)}</span></div>
                        {Number(quote.discount_amount) > 0 && <div className="discount-row"><span>Discount</span><span>−{money(quote.discount_amount, quote.currency)}</span></div>}
                        <div><span>Tax</span><span>{money(quote.tax_amount, quote.currency)}</span></div>
                        <div><span>Service fee</span><span>{money(quote.service_fee, quote.currency)}</span></div>
                        <div className="total-row"><strong>Total</strong><strong>{money(quote.final_amount, quote.currency)}</strong></div>
                      </div>
                      <label className="payment-label">Payment method<select value={paymentMethod} onChange={(event) => setPaymentMethod(event.target.value)}><option value="CARD">Credit or debit card</option><option value="UPI">UPI</option><option value="NET_BANKING">Net banking</option><option value="WALLET">Wallet</option></select></label>
                      <div className="payment-note"><LockKeyhole size={14} /> Secure checkout · Payment is simulated in this demo</div>
                      {checkoutError && <p className="inline-error">{checkoutError}</p>}
                      <button className="button button-dark full-width checkout-pay" disabled={checkoutLoading} onClick={() => void completeCheckout()}>{checkoutLoading ? <><LoaderCircle size={17} className="spin" /> Confirming…</> : <>Confirm & pay {money(quote.final_amount, quote.currency)} <ArrowRight size={16} /></>}</button>
                    </div>
                  ) : (
                    <div className="seat-picker">
                      <div className="seat-picker-heading"><div><span className="checkout-step">01</span><div><h3>Pick your seats</h3><p>Choose up to 8 · {availableCount} available</p></div></div><span className="seat-legend"><i /> Available</span></div>
                      {seatsLoading ? <div className="seats-loading"><LoaderCircle size={20} className="spin" /> Finding seats…</div> : seats.length ? (
                        <div className="seat-grid">
                          {seatGroups.map((group) => <div className="seat-row-group" key={group.label}>
                            <span className="seat-row-label">{group.label}</span>
                            <div className="seat-row-seats">{group.seats.map((seat) => {
                              const selected = selectedSeats.includes(seat.event_seat_id)
                              const available = seat.status === 'AVAILABLE'
                              return <button
                                key={seat.event_seat_id}
                                className={`seat-option ${available ? '' : 'unavailable'} ${selected ? 'selected' : ''}`}
                                disabled={!available || Boolean(reservation)}
                                aria-pressed={selected}
                                aria-label={`${group.label}, seat ${seat.seat_number}${available ? '' : ', unavailable'}`}
                                title={`${group.label}, seat ${seat.seat_number} · ${money(seat.current_price, defaultCurrency)}`}
                                onClick={() => toggleSeat(seat.event_seat_id)}
                              >
                                {selected ? <Check size={13} /> : seat.seat_number}
                              </button>
                            })}</div>
                          </div>)}
                        </div>
                      ) : <p className="no-seats">Seat selection isn’t available for this event right now.</p>}
                      {selectedSeats.length > 0 && <div className="selection-summary"><span>{selectedSeats.length} seat{selectedSeats.length > 1 ? 's' : ''} selected<small>{selectedSeatNames.join(' · ')}</small></span><strong>{money(selectedTotal, defaultCurrency)}</strong></div>}
                      {checkoutError && <p className="inline-error">{checkoutError}</p>}
                      <button className="button button-dark full-width checkout-pay" disabled={checkoutLoading || !selectedSeats.length} onClick={() => void reserveSeats()}>{checkoutLoading ? <><LoaderCircle size={17} className="spin" /> Holding your seats…</> : <>Continue to checkout <ArrowRight size={16} /></>}</button>
                      <p className="checkout-footnote">Your seats are held for 10 minutes while you check out.</p>
                    </div>
                  )}
                </div>
              </>
            )}
          </section>
        </div>
      )}

      {authMode && <AuthDialog
        mode={authMode}
        error={authError}
        loading={authLoading}
        onSubmit={(event) => void submitAuth(event)}
        onClose={() => routeNavigate('/')}
        onSwitch={() => { setAuthError(''); routeNavigate(authMode === 'login' ? '/register' : '/login') }}
      />}
    </div>
  )
}

export default App
