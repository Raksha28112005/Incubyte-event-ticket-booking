import { useCallback, useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import AdminEventForm from '../components/AdminEventForm'
import ErrorMessage from '../components/ErrorMessage'
import LoadingSpinner from '../components/LoadingSpinner'
import SuccessMessage from '../components/SuccessMessage'
import { extractApiErrorMessage } from '../services/api'
import {
  addEventSeats,
  createEvent,
  deleteEvent,
  fetchUpcomingEvents,
  updateEvent,
} from '../services/eventService'

function formatEventDate(value) {
  if (!value) return 'N/A'
  return new Date(value).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export default function AdminDashboardPage() {
  const navigate = useNavigate()
  const location = useLocation()

  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [editingEvent, setEditingEvent] = useState(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState(null)
  const [deletingId, setDeletingId] = useState(null)

  const [seatInputs, setSeatInputs] = useState({})
  const [addingSeatsId, setAddingSeatsId] = useState(null)

  const handleAuthOrApiError = useCallback(
    (err, fallbackMessage) => {
      if (err?.response?.status === 401) {
        navigate('/login', { state: { from: location }, replace: true })
        return
      }
      setError(extractApiErrorMessage(err, fallbackMessage))
    },
    [navigate, location],
  )

  const loadEvents = useCallback(
    async (isCancelled = () => false) => {
      setLoading(true)
      setError('')
      try {
        const data = await fetchUpcomingEvents()
        if (!isCancelled()) {
          setEvents(data)
        }
      } catch (err) {
        if (!isCancelled()) {
          handleAuthOrApiError(err, 'Unable to load events.')
        }
      } finally {
        if (!isCancelled()) {
          setLoading(false)
        }
      }
    },
    [handleAuthOrApiError],
  )

  useEffect(() => {
    let cancelled = false
    async function init() {
      await loadEvents(() => cancelled)
    }
    init()
    return () => {
      cancelled = true
    }
  }, [loadEvents])

  const handleFormSubmit = async (payload) => {
    setError('')
    setSuccess('')
    setSubmitting(true)
    try {
      if (editingEvent) {
        const updated = await updateEvent(editingEvent.id, payload)
        setSuccess(`Event "${updated.name}" (${updated.event_code}) updated.`)
        setEditingEvent(null)
      } else {
        const created = await createEvent(payload)
        setSuccess(`Event "${created.name}" (${created.event_code}) created.`)
      }
      await loadEvents()
      return true
    } catch (err) {
      handleAuthOrApiError(
        err,
        editingEvent ? 'Failed to update event.' : 'Failed to create event.',
      )
      return false
    } finally {
      setSubmitting(false)
    }
  }

  const handleDeleteConfirm = async (eventItem) => {
    setError('')
    setSuccess('')
    setDeletingId(eventItem.id)
    try {
      await deleteEvent(eventItem.id)
      setConfirmDeleteId(null)
      if (editingEvent?.id === eventItem.id) {
        setEditingEvent(null)
      }
      setSuccess(`Event "${eventItem.name}" (${eventItem.event_code}) deleted.`)
      await loadEvents()
    } catch (err) {
      handleAuthOrApiError(err, 'Failed to delete event.')
      setConfirmDeleteId(null)
    } finally {
      setDeletingId(null)
    }
  }

  const handleAddSeats = async (eventItem) => {
    const rawValue = seatInputs[eventItem.id] ?? ''
    const seatsToAdd = Number(rawValue)
    if (rawValue.trim() === '' || !Number.isInteger(seatsToAdd) || seatsToAdd < 1) {
      setError('Additional seats must be a whole number of at least 1.')
      return
    }

    setError('')
    setSuccess('')
    setAddingSeatsId(eventItem.id)
    try {
      const updated = await addEventSeats(eventItem.id, seatsToAdd)
      setSeatInputs((prev) => ({ ...prev, [eventItem.id]: '' }))
      setSuccess(
        `Added ${seatsToAdd} seat(s) to "${updated.name}". Available seats: ${updated.available_seats}.`,
      )
      await loadEvents()
    } catch (err) {
      handleAuthOrApiError(err, 'Failed to add seats.')
    } finally {
      setAddingSeatsId(null)
    }
  }

  const totalSeats = events.reduce(
    (sum, item) => sum + Number(item.available_seats || 0),
    0,
  )

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Admin Dashboard</h1>
          <p className="mt-1 text-sm text-slate-500">
            Create, update, delete, and manage seat inventory for upcoming events.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm shadow-xs">
            <span className="text-slate-500">Upcoming Events: </span>
            <span className="font-bold text-indigo-700">{events.length}</span>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm shadow-xs">
            <span className="text-slate-500">Available Seats: </span>
            <span className="font-bold text-emerald-700">{totalSeats}</span>
          </div>
        </div>
      </div>

      <SuccessMessage message={success} />
      <ErrorMessage message={error} />

      <AdminEventForm
        key={editingEvent ? `edit-${editingEvent.id}` : 'create-new'}
        initialEvent={editingEvent}
        submitting={submitting}
        onSubmit={handleFormSubmit}
        onCancel={editingEvent ? () => setEditingEvent(null) : undefined}
      />

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900">Manage Events</h2>
          <span className="text-xs font-medium text-slate-500">
            {events.length} record(s)
          </span>
        </div>

        {loading ? (
          <LoadingSpinner label="Loading admin event inventory..." />
        ) : events.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
            No upcoming events found. Create one using the form above.
          </div>
        ) : (
          <div className="space-y-4">
            {/* Desktop table */}
            <div className="hidden overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-xs lg:block">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Event</th>
                    <th className="px-4 py-3">Venue</th>
                    <th className="px-4 py-3">Date &amp; Time</th>
                    <th className="px-4 py-3">Price</th>
                    <th className="px-4 py-3">Seats</th>
                    <th className="px-4 py-3">Add Seats</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {events.map((item) => {
                    const isDeleting = deletingId === item.id
                    const isConfirmingDelete = confirmDeleteId === item.id
                    const isAddingSeats = addingSeatsId === item.id

                    return (
                      <tr key={item.id} className="hover:bg-slate-50/70">
                        <td className="px-4 py-3.5">
                          <div className="font-semibold text-slate-900">
                            {item.name}
                          </div>
                          <div className="mt-0.5 flex items-center gap-2 text-xs text-slate-500">
                            <span className="font-mono text-indigo-700">
                              {item.event_code}
                            </span>
                            <span>&bull;</span>
                            <span className="capitalize">{item.category}</span>
                          </div>
                        </td>
                        <td className="px-4 py-3.5 text-slate-700">{item.venue}</td>
                        <td className="px-4 py-3.5 text-slate-700">
                          {formatEventDate(item.date_time)}
                        </td>
                        <td className="px-4 py-3.5 font-semibold text-slate-900">
                          ${Number(item.ticket_price).toFixed(2)}
                        </td>
                        <td className="px-4 py-3.5 font-semibold text-emerald-700">
                          {item.available_seats}
                        </td>
                        <td className="px-4 py-3.5">
                          <div className="flex items-center gap-1.5">
                            <input
                              type="number"
                              min={1}
                              step={1}
                              aria-label={`Add seats to ${item.name}`}
                              placeholder="+Seats"
                              value={seatInputs[item.id] ?? ''}
                              onChange={(e) =>
                                setSeatInputs((prev) => ({
                                  ...prev,
                                  [item.id]: e.target.value,
                                }))
                              }
                              disabled={isAddingSeats}
                              className="w-20 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
                            />
                            <button
                              type="button"
                              onClick={() => handleAddSeats(item)}
                              disabled={isAddingSeats}
                              className="rounded-lg bg-indigo-50 px-2.5 py-1.5 text-xs font-semibold text-indigo-700 transition hover:bg-indigo-100 disabled:opacity-60"
                            >
                              {isAddingSeats ? '...' : 'Add'}
                            </button>
                          </div>
                        </td>
                        <td className="px-4 py-3.5 text-right">
                          {isConfirmingDelete ? (
                            <div className="inline-flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => handleDeleteConfirm(item)}
                                disabled={isDeleting}
                                className="rounded-lg bg-rose-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-500 disabled:opacity-60"
                              >
                                {isDeleting ? 'Deleting...' : 'Confirm'}
                              </button>
                              <button
                                type="button"
                                onClick={() => setConfirmDeleteId(null)}
                                disabled={isDeleting}
                                className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                              >
                                Cancel
                              </button>
                            </div>
                          ) : (
                            <div className="inline-flex items-center gap-2">
                              <button
                                type="button"
                                onClick={() => {
                                  setEditingEvent(item)
                                  setConfirmDeleteId(null)
                                  setError('')
                                  window.scrollTo({ top: 0, behavior: 'smooth' })
                                }}
                                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-100"
                              >
                                Edit
                              </button>
                              <button
                                type="button"
                                onClick={() => setConfirmDeleteId(item.id)}
                                className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-100"
                              >
                                Delete
                              </button>
                            </div>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>

            {/* Mobile / Tablet cards */}
            <div className="space-y-3 lg:hidden">
              {events.map((item) => {
                const isDeleting = deletingId === item.id
                const isConfirmingDelete = confirmDeleteId === item.id
                const isAddingSeats = addingSeatsId === item.id

                return (
                  <article
                    key={item.id}
                    className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="font-mono text-xs font-semibold text-indigo-700">
                          {item.event_code}
                        </span>
                        <h3 className="text-base font-bold text-slate-900">
                          {item.name}
                        </h3>
                        <p className="text-xs capitalize text-slate-500">
                          {item.category} &bull; {item.venue}
                        </p>
                      </div>
                      <span className="text-sm font-bold text-slate-900">
                        ${Number(item.ticket_price).toFixed(2)}
                      </span>
                    </div>

                    <div className="mt-3 flex flex-wrap justify-between gap-2 text-xs text-slate-600">
                      <span>{formatEventDate(item.date_time)}</span>
                      <span className="font-semibold text-emerald-700">
                        {item.available_seats} seats left
                      </span>
                    </div>

                    <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
                      <div className="flex items-center gap-1.5">
                        <input
                          type="number"
                          min={1}
                          step={1}
                          aria-label={`Add seats to ${item.name}`}
                          placeholder="+Seats"
                          value={seatInputs[item.id] ?? ''}
                          onChange={(e) =>
                            setSeatInputs((prev) => ({
                              ...prev,
                              [item.id]: e.target.value,
                            }))
                          }
                          disabled={isAddingSeats}
                          className="w-20 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs focus:border-indigo-500 focus:outline-none"
                        />
                        <button
                          type="button"
                          onClick={() => handleAddSeats(item)}
                          disabled={isAddingSeats}
                          className="rounded-lg bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700"
                        >
                          {isAddingSeats ? '...' : 'Add Seats'}
                        </button>
                      </div>

                      {isConfirmingDelete ? (
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => handleDeleteConfirm(item)}
                            disabled={isDeleting}
                            className="rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white"
                          >
                            {isDeleting ? 'Deleting...' : 'Confirm Delete'}
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(null)}
                            disabled={isDeleting}
                            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-semibold text-slate-700"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => {
                              setEditingEvent(item)
                              setConfirmDeleteId(null)
                              setError('')
                              window.scrollTo({ top: 0, behavior: 'smooth' })
                            }}
                            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700"
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(item.id)}
                            className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700"
                          >
                            Delete
                          </button>
                        </div>
                      )}
                    </div>
                  </article>
                )
              })}
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
