import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import ErrorMessage from './ErrorMessage'
import SuccessMessage from './SuccessMessage'
import { extractApiErrorMessage } from '../services/api'
import { bookEventTickets } from '../services/bookingService'

export default function EventCard({ event, onBooked }) {
  const navigate = useNavigate()
  const location = useLocation()
  const [nowMs] = useState(() => Date.now())
  const [isBookingOpen, setIsBookingOpen] = useState(false)
  const [ticketInput, setTicketInput] = useState('1')
  const [bookingLoading, setBookingLoading] = useState(false)
  const [bookingError, setBookingError] = useState('')
  const [bookingSuccess, setBookingSuccess] = useState('')

  const eventDate = event.date_time ? new Date(event.date_time) : null
  const formattedDate = eventDate
    ? eventDate.toLocaleDateString(undefined, { dateStyle: 'medium' })
    : 'TBD'
  const formattedTime = eventDate
    ? eventDate.toLocaleTimeString(undefined, { timeStyle: 'short' })
    : ''

  const isSoldOut = event.available_seats <= 0
  const hasStarted = eventDate ? eventDate.getTime() <= nowMs : false
  const isBookingDisabled = isSoldOut || hasStarted

  const parsedTickets = Number(ticketInput)
  const isWholePositiveInt =
    ticketInput.trim() !== '' &&
    Number.isInteger(parsedTickets) &&
    parsedTickets >= 1

  const handleBookConfirm = async (submitEvent) => {
    submitEvent.preventDefault()
    setBookingError('')
    setBookingSuccess('')

    if (isBookingDisabled) {
      setBookingError(
        hasStarted
          ? 'This event has already started.'
          : 'This event is currently sold out.',
      )
      return
    }
    if (!isWholePositiveInt) {
      setBookingError('Enter a whole number of tickets (at least 1).')
      return
    }
    if (parsedTickets > event.available_seats) {
      setBookingError(`Only ${event.available_seats} seat(s) available.`)
      return
    }

    setBookingLoading(true)
    try {
      const booking = await bookEventTickets(event.id, parsedTickets)
      setBookingSuccess(
        `Booked ${booking.tickets} ticket(s) — Total $${Number(booking.total_price).toFixed(2)}.`,
      )
      setIsBookingOpen(false)
      setTicketInput('1')
      if (onBooked) {
        await onBooked(event.id, booking)
      }
    } catch (err) {
      if (err?.response?.status === 401) {
        navigate('/login', { state: { from: location }, replace: true })
        return
      }
      setBookingError(
        extractApiErrorMessage(err, 'Unable to book tickets for this event.'),
      )
    } finally {
      setBookingLoading(false)
    }
  }

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs transition hover:shadow-md">
      <div>
        <div className="mb-3 flex items-center justify-between gap-2">
          <span className="inline-flex rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-semibold uppercase tracking-wide text-indigo-700">
            {event.category}
          </span>
          <span className="font-mono text-xs text-slate-400">{event.event_code}</span>
        </div>

        <h3 className="text-lg font-semibold text-slate-900">{event.name}</h3>
        {event.description && (
          <p className="mt-1.5 line-clamp-2 text-sm text-slate-600">
            {event.description}
          </p>
        )}

        <dl className="mt-4 space-y-1.5 text-sm text-slate-600">
          <div className="flex justify-between gap-2">
            <dt className="text-slate-400">Venue</dt>
            <dd className="text-right font-medium text-slate-700">{event.venue}</dd>
          </div>
          <div className="flex justify-between gap-2">
            <dt className="text-slate-400">Date &amp; Time</dt>
            <dd className="text-right font-medium text-slate-700">
              {formattedDate}
              {formattedTime ? ` • ${formattedTime}` : ''}
            </dd>
          </div>
          <div className="flex justify-between gap-2">
            <dt className="text-slate-400">Availability</dt>
            <dd
              className={`font-semibold ${
                hasStarted || isSoldOut ? 'text-rose-600' : 'text-emerald-600'
              }`}
            >
              {hasStarted
                ? 'Event Started'
                : isSoldOut
                  ? 'Sold Out'
                  : `${event.available_seats} seats left`}
            </dd>
          </div>
        </dl>
      </div>

      <div className="mt-5 space-y-3 border-t border-slate-100 pt-4">
        <SuccessMessage message={bookingSuccess} />
        <ErrorMessage message={bookingError} />

        {isBookingOpen && !isBookingDisabled && (
          <form
            onSubmit={handleBookConfirm}
            noValidate
            className="space-y-2.5 rounded-xl bg-slate-50 p-3"
          >
            <div className="flex items-center justify-between gap-2">
              <label
                htmlFor={`card-tickets-${event.id}`}
                className="text-xs font-medium text-slate-700"
              >
                Tickets
              </label>
              <input
                id={`card-tickets-${event.id}`}
                type="number"
                min={1}
                max={event.available_seats}
                step={1}
                value={ticketInput}
                onChange={(e) => {
                  setTicketInput(e.target.value)
                  setBookingError('')
                }}
                disabled={bookingLoading}
                className="w-20 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-center text-sm font-semibold focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div className="flex items-center justify-between text-xs text-slate-600">
              <span>Total</span>
              <span className="font-bold text-indigo-700">
                $
                {isWholePositiveInt
                  ? (Number(event.ticket_price) * parsedTickets).toFixed(2)
                  : '0.00'}
              </span>
            </div>
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={bookingLoading}
                className="flex-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-indigo-500 disabled:opacity-60"
              >
                {bookingLoading ? 'Booking...' : 'Confirm Book'}
              </button>
              <button
                type="button"
                onClick={() => {
                  setIsBookingOpen(false)
                  setBookingError('')
                }}
                disabled={bookingLoading}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-white"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        <div className="flex items-center justify-between gap-2">
          <span className="text-lg font-bold text-slate-900">
            ${Number(event.ticket_price).toFixed(2)}
          </span>
          <div className="flex items-center gap-2">
            <Link
              to={`/events/${event.id}`}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              View Details
            </Link>
            <button
              type="button"
              disabled={isBookingDisabled}
              onClick={() => {
                setBookingError('')
                setBookingSuccess('')
                setIsBookingOpen((prev) => !prev)
              }}
              className="rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white transition hover:from-indigo-500 hover:to-violet-500 disabled:cursor-not-allowed disabled:from-slate-300 disabled:to-slate-300 disabled:text-slate-500"
            >
              {hasStarted ? 'Started' : isSoldOut ? 'Sold Out' : 'Book'}
            </button>
          </div>
        </div>
      </div>
    </article>
  )
}
