import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import ErrorMessage from '../components/ErrorMessage'
import LoadingSpinner from '../components/LoadingSpinner'
import SuccessMessage from '../components/SuccessMessage'
import { extractApiErrorMessage } from '../services/api'
import { cancelBooking, fetchMyBookings } from '../services/bookingService'
import { fetchEventById } from '../services/eventService'

function formatDateTime(value) {
  if (!value) return 'N/A'
  return new Date(value).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export default function MyBookingsPage() {
  const navigate = useNavigate()
  const location = useLocation()

  const [bookings, setBookings] = useState([])
  const [eventsById, setEventsById] = useState({})
  const [nowMs, setNowMs] = useState(() => Date.now())
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [confirmingBookingId, setConfirmingBookingId] = useState(null)
  const [cancellingBookingId, setCancellingBookingId] = useState(null)

  const loadBookingsAndEvents = useCallback(
    async (isCancelled = () => false) => {
      setLoading(true)
      setError('')
      try {
        const bookingList = await fetchMyBookings()
        if (isCancelled()) return

        const uniqueEventIds = [
          ...new Set(bookingList.map((booking) => booking.event_id)),
        ]
        const eventResults = await Promise.allSettled(
          uniqueEventIds.map((eventId) => fetchEventById(eventId)),
        )
        if (isCancelled()) return

        const eventMap = {}
        eventResults.forEach((result) => {
          if (result.status === 'fulfilled' && result.value) {
            eventMap[result.value.id] = result.value
          }
        })

        setBookings(bookingList)
        setEventsById(eventMap)
        setNowMs(Date.now())
      } catch (err) {
        if (isCancelled()) return
        if (err?.response?.status === 401) {
          navigate('/login', { state: { from: location }, replace: true })
          return
        }
        setError(extractApiErrorMessage(err, 'Unable to load your bookings.'))
      } finally {
        if (!isCancelled()) {
          setLoading(false)
        }
      }
    },
    [navigate, location],
  )

  useEffect(() => {
    let cancelled = false
    async function init() {
      await loadBookingsAndEvents(() => cancelled)
    }
    init()
    return () => {
      cancelled = true
    }
  }, [loadBookingsAndEvents])

  const handleConfirmCancel = async (bookingId) => {
    setError('')
    setSuccessMessage('')
    setCancellingBookingId(bookingId)
    try {
      const updated = await cancelBooking(bookingId)
      setConfirmingBookingId(null)
      setSuccessMessage(
        `Booking #${updated.id} has been cancelled and ${updated.tickets} seat(s) were restored.`,
      )
      await loadBookingsAndEvents()
    } catch (err) {
      if (err?.response?.status === 401) {
        navigate('/login', { state: { from: location }, replace: true })
        return
      }
      setError(extractApiErrorMessage(err, 'Unable to cancel booking.'))
      setConfirmingBookingId(null)
    } finally {
      setCancellingBookingId(null)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
          <p className="mt-1 text-sm text-slate-500">
            Review your reservations and cancel eligible upcoming bookings.
          </p>
        </div>
        <Link
          to="/"
          className="rounded-lg border border-indigo-200 px-4 py-2 text-sm font-semibold text-indigo-700 transition hover:bg-indigo-50"
        >
          Browse Events
        </Link>
      </div>

      <SuccessMessage message={successMessage} />
      <ErrorMessage message={error} />

      {loading ? (
        <LoadingSpinner label="Loading your bookings..." />
      ) : bookings.length === 0 && !error ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
          <p className="text-base font-semibold text-slate-800">No bookings yet</p>
          <p className="mt-1 text-sm text-slate-500">
            You haven&apos;t reserved any event tickets yet.
          </p>
          <Link
            to="/"
            className="mt-4 inline-block rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:from-indigo-500 hover:to-violet-500"
          >
            Explore Events
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => {
            const event = eventsById[booking.event_id]
            const isConfirmed = booking.status === 'confirmed'
            const eventStartMs = event?.date_time
              ? new Date(event.date_time).getTime()
              : null
            const hasEventStarted = eventStartMs !== null && eventStartMs <= nowMs
            const canCancel = isConfirmed && !hasEventStarted
            const isConfirming = confirmingBookingId === booking.id
            const isCancelling = cancellingBookingId === booking.id

            return (
              <article
                key={booking.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6"
              >
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-indigo-700">
                        {event?.event_code || `EVT-${booking.event_id}`}
                      </span>
                      <span className="text-xs text-slate-400">
                        Booking #{booking.id}
                      </span>
                    </div>
                    <h2 className="mt-1 text-lg font-bold text-slate-900">
                      {event ? (
                        <Link
                          to={`/events/${event.id}`}
                          className="hover:text-indigo-600"
                        >
                          {event.name}
                        </Link>
                      ) : (
                        `Event #${booking.event_id}`
                      )}
                    </h2>
                    {event?.venue && (
                      <p className="mt-0.5 text-sm text-slate-500">{event.venue}</p>
                    )}
                  </div>

                  <span
                    className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wide ${
                      isConfirmed
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {booking.status}
                  </span>
                </div>

                <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-5">
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-slate-400">
                      Event Date &amp; Time
                    </dt>
                    <dd className="mt-0.5 font-medium text-slate-800">
                      {event?.date_time ? formatDateTime(event.date_time) : 'Unavailable'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-slate-400">
                      Tickets
                    </dt>
                    <dd className="mt-0.5 font-medium text-slate-800">
                      {booking.tickets}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-slate-400">
                      Price / Ticket
                    </dt>
                    <dd className="mt-0.5 font-medium text-slate-800">
                      ${Number(booking.price_per_ticket_at_booking).toFixed(2)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-slate-400">
                      Total Price
                    </dt>
                    <dd className="mt-0.5 font-bold text-indigo-700">
                      ${Number(booking.total_price).toFixed(2)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-xs uppercase tracking-wide text-slate-400">
                      Booked On
                    </dt>
                    <dd className="mt-0.5 font-medium text-slate-800">
                      {formatDateTime(booking.booked_at || booking.created_at)}
                    </dd>
                  </div>
                </dl>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                  <div className="text-xs text-slate-500">
                    {!isConfirmed
                      ? 'This booking has been cancelled.'
                      : hasEventStarted
                        ? 'Cancellation closed because this event has already started.'
                        : 'Eligible for cancellation before the event starts.'}
                  </div>

                  {canCancel && (
                    <div>
                      {isConfirming ? (
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-xs font-medium text-rose-700">
                            Confirm cancellation?
                          </span>
                          <button
                            type="button"
                            onClick={() => handleConfirmCancel(booking.id)}
                            disabled={isCancelling}
                            className="rounded-lg bg-rose-600 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-rose-500 disabled:cursor-not-allowed disabled:opacity-60"
                          >
                            {isCancelling ? 'Cancelling...' : 'Confirm Cancel'}
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmingBookingId(null)}
                            disabled={isCancelling}
                            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 disabled:opacity-60"
                          >
                            Keep Booking
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setConfirmingBookingId(booking.id)}
                          disabled={cancellingBookingId !== null}
                          className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-xs font-semibold text-rose-700 transition hover:bg-rose-100 disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          Cancel Booking
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
