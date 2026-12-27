import { useState } from 'react'
import { ArrowRight, CalendarDays, LoaderCircle, Ticket } from 'lucide-react'
import { apiRequest } from '../../../api'
import PaginationControls from '../../../shared/components/PaginationControls'
import { money } from '../../../shared/formatters'
import type { Booking, TicketItem } from '../types'

export default function TicketsPage({
  bookings,
  loading,
  error,
  onRefresh,
  onExplore,
}: {
  bookings: Booking[]
  loading: boolean
  error: string
  onRefresh: () => void
  onExplore: () => void
}) {
  const [ticketCodes, setTicketCodes] = useState<Record<number, TicketItem[]>>({})
  const [ticketErrors, setTicketErrors] = useState<Record<number, string>>({})
  const [expanded, setExpanded] = useState<number | null>(null)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  const pageCount = Math.max(1, Math.ceil(bookings.length / pageSize))
  const currentPage = Math.min(page, pageCount)
  const visibleBookings = bookings.slice((currentPage - 1) * pageSize, currentPage * pageSize)

  async function toggleTickets(booking: Booking) {
    if (expanded === booking.id) {
      setExpanded(null)
      return
    }
    setExpanded(booking.id)
    if (ticketCodes[booking.id]) return
    try {
      const tickets = await apiRequest<TicketItem[]>(`/bookings/${booking.id}/tickets/`)
      setTicketCodes((current) => ({ ...current, [booking.id]: tickets }))
    } catch (requestError) {
      setTicketErrors((current) => ({ ...current, [booking.id]: requestError instanceof Error ? requestError.message : 'Tickets could not be loaded.' }))
    }
  }

  return (
    <section className="bookings-page section-wrap">
      <div className="eyebrow"><span className="eyebrow-dot" /> YOUR GOOD TIMES</div>
      <div className="bookings-title-row"><div><h1>My <em>tickets.</em></h1><p>All the plans you’ve made, right here.</p></div><button className="button button-outline" onClick={onExplore}>Find more events <ArrowRight size={15} /></button></div>
      {loading ? <div className="bookings-loading"><LoaderCircle size={20} className="spin" /> Gathering your tickets…</div>
        : error ? <div className="notice error-notice">{error}<button onClick={onRefresh}>Try again</button></div>
          : bookings.length ? <>
            <div className="booking-list">{visibleBookings.map((booking) => (
              <article className="booking-card" key={booking.id}>
                <div className="booking-icon"><Ticket size={22} /></div>
                <div className="booking-main"><span className="booking-reference">BOOKING {booking.booking_reference}</span><h3>{booking.event_title}</h3><p><CalendarDays size={14} /> {new Date(booking.booked_at || booking.created_at).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}</p></div>
                <div className="booking-status"><span className={`status-pill status-${booking.status.toLowerCase()}`}>{booking.status.toLowerCase().replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())}</span><strong>{money(booking.final_amount)}</strong></div>
                <button className="booking-tickets-button" onClick={() => void toggleTickets(booking)}>{expanded === booking.id ? 'Hide tickets' : 'View tickets'} <ArrowRight size={15} /></button>
                {expanded === booking.id && <div className="booking-ticket-details">{ticketErrors[booking.id] ? <p className="inline-error">{ticketErrors[booking.id]}</p> : ticketCodes[booking.id]?.length ? ticketCodes[booking.id].map((ticket) => <div key={ticket.id}><Ticket size={16} /><span>{ticket.ticket_code}</span><span className="ticket-status">{ticket.status.toLowerCase().replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())}</span></div>) : <p>Tickets haven’t been issued for this booking yet.</p>}</div>}
              </article>
            ))}</div>
            <PaginationControls
              total={bookings.length}
              page={currentPage}
              pageSize={pageSize}
              onPageChange={setPage}
              onPageSizeChange={(size) => { setPageSize(size); setPage(1) }}
            />
          </>
            : <div className="empty-events bookings-empty"><span className="empty-icon"><Ticket size={23} /></span><h3>Your next story starts here</h3><p>You haven’t booked any tickets yet. Let’s find something worth going to.</p><button className="button button-dark" onClick={onExplore}>Explore events <ArrowRight size={15} /></button></div>}
    </section>
  )
}
