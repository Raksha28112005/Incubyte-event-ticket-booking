import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import ErrorMessage from '../components/ErrorMessage'
import LoadingSpinner from '../components/LoadingSpinner'
import SuccessMessage from '../components/SuccessMessage'
import { extractApiErrorMessage } from '../services/api'
import { bookEventTickets } from '../services/bookingService'
import { fetchEventById } from '../services/eventService'

export default function EventDetailsPage() {
  const { eventId } = useParams()
  const navigate = useNavigate()
  const location = useLocation()

  const [event, setEvent] = useState(null)
  const [nowMs, setNowMs] = useState(() => Date.now())
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState('')

  const [ticketInput, setTicketInput] = useState('1')
  const [bookingLoading, setBookingLoading] = useState(false)
  const [bookingError, setBookingError] = useState('')
  const [confirmedBooking, setConfirmedBooking] = useState(null)

  const refreshEvent = useCallback(async () => {
    const data = await fetchEventById(eventId)
    setEvent(data)
    setNowMs(Date.now())
    return data
  }, [eventId])

  useEffect(() => {
    let cancelled = false
    async function loadInitialEvent() {
      setLoading(true)
      setLoadError('')
      try {
        const data = await fetchEventById(eventId)
        if (!cancelled) {
          setEvent(data)
          setNowMs(Date.now())
        }
      } catch (err) {
        if (!cancelled) {
          if (err?.response?.status === 401) {
            navigate('/login', { state: { from: location }, replace: true })
            return
          }
          setLoadError(extractApiErrorMessage(err, 'Unable to load event details.'))
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadInitialEvent()
    return () => {
      cancelled = true
    }
  }, [eventId, navigate, location])

  if (loading) {
    return <LoadingSpinner label="Loading event details..." />
  }

  const eventDate = event?.date_time ? new Date(event.date_time) : null
  const formattedDate = eventDate
    ? eventDate.toLocaleDateString(undefined, { dateStyle: 'full' })
    : 'TBD'
  const formattedTime = eventDate
    ? eventDate.toLocaleTimeString(undefined, { timeStyle: 'short' })
    : 'TBD'

  const isSoldOut = Boolean(event && event.available_seats <= 0)
  const hasStarted = Boolean(eventDate && eventDate.getTime() <= nowMs)
  const isBookingUnavailable = isSoldOut || hasStarted

  const parsedTickets = Number(ticketInput)
  const isWholePositiveInt =
    ticketInput.trim() !== '' &&
    Number.isInteger(parsedTickets) &&
    parsedTickets >= 1

  const estimatedTotal =
    event && isWholePositiveInt
      ? (Number(event.ticket_price) * parsedTickets).toFixed(2)
      : '0.00'

  const handleStep = (delta) => {
    if (!event) return
    const current = isWholePositiveInt ? parsedTickets : 1
    const next = Math.max(1, Math.min(event.available_seats || 1, current + delta))
    setTicketInput(String(next))
    setBookingError('')
  }

  const validateQuantity = () => {
    if (!event) return 'Event details are unavailable.'
    if (hasStarted) return 'This event has already started and cannot be booked.'
    if (isSoldOut) return 'This event is sold out.'
    if (!isWholePositiveInt) {
      return 'Please enter a whole number of tickets (at least 1).'
    }
    if (parsedTickets > event.available_seats) {
      return `Only ${event.available_seats} seat(s) remain for this event.`
    }
    return ''
  }

  const handleBookSubmit = async (submitEvent) => {
    submitEvent.preventDefault()
    setBookingError('')
    setConfirmedBooking(null)

    const validationError = validateQuantity()
    if (validationError) {
      setBookingError(validationError)
      return
    }

    setBookingLoading(true)
    try {
      const booking = await bookEventTickets(event.id, parsedTickets)
      setConfirmedBooking(booking)
      const updatedEvent = await refreshEvent()
      if (updatedEvent.available_seats > 0) {
        setTicketInput('1')
      }
    } catch (err) {
      if (err?.response?.status === 401) {
        setBookingError('Your session has expired. Redirecting to sign in...')
        navigate('/login', { state: { from: location }, replace: true })
        return
      }
      setBookingError(
        extractApiErrorMessage(err, 'Unable to complete booking. Please try again.'),
      )
      try {
        await refreshEvent()
      } catch {
        // Keep primary booking error message visible.
      }
    } finally {
      setBookingLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <Link
        to="/"
        className="inline-flex items-center text-sm font-medium text-indigo-600 hover:text-indigo-500"
      >
        &larr; Back to events
      </Link>

      <ErrorMessage message={loadError} />

      {event && (
        <div className="grid gap-6 lg:grid-cols-3">
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8 lg:col-span-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-indigo-700">
                {event.category}
              </span>
              <span className="rounded-md bg-slate-100 px-2.5 py-1 font-mono text-xs font-medium text-slate-600">
                Code: {event.event_code}
              </span>
            </div>

            <h1 className="mt-4 text-2xl font-bold text-slate-900 sm:text-3xl">
              {event.name}
            </h1>
            {event.description && (
              <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
                {event.description}
              </p>
            )}

            <dl className="mt-6 grid gap-4 rounded-xl bg-slate-50 p-4 sm:grid-cols-2">
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  Venue
                </dt>
                <dd className="mt-1 font-semibold text-slate-800">{event.venue}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  Category
                </dt>
                <dd className="mt-1 font-semibold capitalize text-slate-800">
                  {event.category}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  Date
                </dt>
                <dd className="mt-1 font-semibold text-slate-800">{formattedDate}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  Time
                </dt>
                <dd className="mt-1 font-semibold text-slate-800">{formattedTime}</dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  Ticket Price
                </dt>
                <dd className="mt-1 text-lg font-bold text-indigo-700">
                  ${Number(event.ticket_price).toFixed(2)}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-slate-400">
                  Available Seats
                </dt>
                <dd
                  className={`mt-1 text-lg font-bold ${
                    isSoldOut ? 'text-rose-600' : 'text-emerald-600'
                  }`}
                >
                  {isSoldOut ? 'Sold Out (0)' : event.available_seats}
                </dd>
              </div>
            </dl>
          </section>

          <aside className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
            <h2 className="text-lg font-bold text-slate-900">Book Tickets</h2>
            <p className="mt-1 text-sm text-slate-500">
              Select the number of seats to reserve immediately.
            </p>

            {isBookingUnavailable && (
              <div
                role="status"
                className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-800"
              >
                {hasStarted
                  ? 'This event has already started. Ticket booking is closed.'
                  : 'This event is currently sold out.'}
              </div>
            )}

            <form onSubmit={handleBookSubmit} noValidate className="mt-5 space-y-4">
              <ErrorMessage message={bookingError} />

              <div>
                <label
                  htmlFor="ticket-quantity"
                  className="block text-sm font-medium text-slate-700"
                >
                  Ticket quantity
                </label>
                <div className="mt-1.5 flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleStep(-1)}
                    disabled={isBookingUnavailable || bookingLoading || parsedTickets <= 1}
                    aria-label="Decrease ticket quantity"
                    className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-300 text-lg font-semibold text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    &minus;
                  </button>
                  <input
                    id="ticket-quantity"
                    name="tickets"
                    type="number"
                    min={1}
                    max={Math.max(1, event.available_seats)}
                    step={1}
                    value={ticketInput}
                    onChange={(e) => {
                      setTicketInput(e.target.value)
                      setBookingError('')
                    }}
                    disabled={isBookingUnavailable || bookingLoading}
                    className="h-10 w-full rounded-lg border border-slate-300 px-3 text-center text-sm font-semibold focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
                  />
                  <button
                    type="button"
                    onClick={() => handleStep(1)}
                    disabled={
                      isBookingUnavailable ||
                      bookingLoading ||
                      (isWholePositiveInt && parsedTickets >= event.available_seats)
                    }
                    aria-label="Increase ticket quantity"
                    className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-300 text-lg font-semibold text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    +
                  </button>
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Max {event.available_seats} seat(s) available
                </p>
              </div>

              <div className="flex items-center justify-between rounded-xl bg-indigo-50/70 px-4 py-3 text-sm">
                <span className="font-medium text-slate-700">Total Price</span>
                <span className="text-lg font-bold text-indigo-700">
                  ${estimatedTotal}
                </span>
              </div>

              <button
                type="submit"
                disabled={isBookingUnavailable || bookingLoading}
                className="w-full rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:from-indigo-500 hover:to-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {hasStarted
                  ? 'Event Started'
                  : isSoldOut
                    ? 'Sold Out'
                    : bookingLoading
                      ? 'Confirming Booking...'
                      : 'Book Tickets'}
              </button>
            </form>

            {confirmedBooking && (
              <div className="mt-5 space-y-3 border-t border-slate-100 pt-5">
                <SuccessMessage
                  message={`Booking #${confirmedBooking.id} confirmed for ${confirmedBooking.tickets} ticket(s)!`}
                />
                <dl className="space-y-1.5 rounded-xl bg-slate-50 p-3.5 text-xs text-slate-600">
                  <div className="flex justify-between">
                    <dt>Status</dt>
                    <dd className="font-semibold uppercase text-emerald-700">
                      {confirmedBooking.status}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt>Unit Price</dt>
                    <dd className="font-medium text-slate-800">
                      ${Number(confirmedBooking.price_per_ticket_at_booking).toFixed(2)}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt>Total Paid</dt>
                    <dd className="font-bold text-slate-900">
                      ${Number(confirmedBooking.total_price).toFixed(2)}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt>Booked At</dt>
                    <dd className="font-medium text-slate-800">
                      {new Date(
                        confirmedBooking.booked_at || confirmedBooking.created_at,
                      ).toLocaleString()}
                    </dd>
                  </div>
                </dl>
                <Link
                  to="/bookings"
                  className="block w-full rounded-lg border border-indigo-200 px-4 py-2 text-center text-sm font-semibold text-indigo-700 transition hover:bg-indigo-50"
                >
                  View My Bookings
                </Link>
              </div>
            )}
          </aside>
        </div>
      )}
    </div>
  )
}
