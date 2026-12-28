import { useState } from 'react'
import { ArrowUpRight, Heart, MapPin } from 'lucide-react'
import { dateParts } from '../../../shared/formatters'
import type { EventSummary } from '../types'

const fallbackImage = 'https://images.unsplash.com/photo-1501386761578-eac5c94b800a?auto=format&fit=crop&w=1200&q=85'

export default function EventCard({
  event,
  image,
  saved,
  onOpen,
  onSave,
}: {
  event: EventSummary
  image: string
  saved: boolean
  onOpen: () => void
  onSave: () => void
}) {
  const date = dateParts(event.start_datetime)
  const [imageFailed, setImageFailed] = useState(false)
  return (
    <article className="event-card">
      <button className="event-image-button" onClick={onOpen} aria-label={`View ${event.title}`}>
        <img src={imageFailed ? fallbackImage : image} alt="" onError={() => setImageFailed(true)} />
        <span className="date-badge"><strong>{date.month}</strong><span>{date.day}</span></span>
        <span className="image-category">{event.category.name}</span>
      </button>
      <button className={`save-event ${saved ? 'is-saved' : ''}`} aria-label={saved ? 'Remove from saved events' : 'Save event'} onClick={onSave}><Heart size={17} fill={saved ? 'currentColor' : 'none'} /></button>
      <button className="event-card-body" onClick={onOpen}>
        <span className="event-card-date">{date.full} <span>·</span> {date.time}</span>
        <h3>{event.title}</h3>
        <span className="event-card-place"><MapPin size={14} /> {event.venue.name}, {event.venue.city}</span>
        <span className="event-card-bottom"><span>Explore event</span><ArrowUpRight size={16} /></span>
      </button>
    </article>
  )
}
