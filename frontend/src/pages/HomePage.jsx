import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import ErrorMessage from '../components/ErrorMessage'
import EventCard from '../components/EventCard'
import EventFilterBar from '../components/EventFilterBar'
import LoadingSpinner from '../components/LoadingSpinner'
import { useAuth } from '../context/AuthContext'
import { extractApiErrorMessage } from '../services/api'
import { fetchUpcomingEvents, searchEvents } from '../services/eventService'

const INITIAL_FILTERS = {
  search: '',
  name: '',
  venue: '',
  category: '',
  start_date: '',
  end_date: '',
  min_price: '',
  max_price: '',
}

function hasAnyFilterValue(filters) {
  return Object.values(filters).some((value) => String(value).trim() !== '')
}

function validateFilters(filters) {
  if (filters.start_date && filters.end_date && filters.start_date > filters.end_date) {
    return 'Start date cannot be after end date.'
  }
  const hasMin = filters.min_price !== ''
  const hasMax = filters.max_price !== ''
  if (hasMin && Number(filters.min_price) < 0) {
    return 'Minimum price cannot be negative.'
  }
  if (hasMax && Number(filters.max_price) < 0) {
    return 'Maximum price cannot be negative.'
  }
  if (hasMin && hasMax && Number(filters.min_price) > Number(filters.max_price)) {
    return 'Minimum price cannot exceed maximum price.'
  }
  return ''
}

export default function HomePage() {
  const { isAuthenticated } = useAuth()
  const [draftFilters, setDraftFilters] = useState(INITIAL_FILTERS)
  const [appliedFilters, setAppliedFilters] = useState(INITIAL_FILTERS)
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const hasActiveFilters = useMemo(
    () => hasAnyFilterValue(appliedFilters),
    [appliedFilters],
  )

  useEffect(() => {
    if (!isAuthenticated) {
      return
    }

    let cancelled = false
    async function loadFilteredEvents() {
      setLoading(true)
      setError('')
      try {
        const data = hasAnyFilterValue(appliedFilters)
          ? await searchEvents(appliedFilters)
          : await fetchUpcomingEvents()
        if (!cancelled) {
          setEvents(data)
        }
      } catch (err) {
        if (!cancelled) {
          setError(extractApiErrorMessage(err, 'Unable to load upcoming events.'))
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    loadFilteredEvents()
    return () => {
      cancelled = true
    }
  }, [isAuthenticated, appliedFilters])

  const handleApplyFilters = () => {
    const validationError = validateFilters(draftFilters)
    if (validationError) {
      setError(validationError)
      return
    }
    setAppliedFilters({ ...draftFilters })
  }

  const handleClearFilters = () => {
    setError('')
    setDraftFilters(INITIAL_FILTERS)
    setAppliedFilters(INITIAL_FILTERS)
  }

  const handleCardBooked = async () => {
    try {
      const refreshed = hasAnyFilterValue(appliedFilters)
        ? await searchEvents(appliedFilters)
        : await fetchUpcomingEvents()
      setEvents(refreshed)
    } catch {
      // Card already shows booking confirmation if background refresh fails.
    }
  }

  const visibleEvents = isAuthenticated ? events : []

  return (
    <div className="space-y-8">
      <section className="rounded-3xl bg-gradient-to-r from-indigo-600 to-violet-600 px-6 py-10 text-white shadow-sm sm:px-10">
        <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
          Discover &amp; Book Upcoming Events
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-indigo-100 sm:text-base">
          Explore live concerts, tech conferences, sports matches, workshops, and theatre
          performances with instant seat confirmation.
        </p>
      </section>

      {!isAuthenticated ? (
        <section className="rounded-2xl border border-slate-200 bg-white p-8 text-center">
          <h2 className="text-xl font-semibold text-slate-900">
            Sign in to view upcoming events
          </h2>
          <p className="mt-2 text-sm text-slate-500">
            The events API requires an authenticated session. Log in or register to browse
            and search available tickets.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link
              to="/login"
              className="rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-500"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="rounded-lg border border-slate-300 px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              Create Account
            </Link>
          </div>
        </section>
      ) : (
        <section className="space-y-6">
          <EventFilterBar
            filters={draftFilters}
            onChange={setDraftFilters}
            onApply={handleApplyFilters}
            onClear={handleClearFilters}
            loading={loading}
            hasActiveFilters={hasActiveFilters}
          />

          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-xl font-bold text-slate-900">
              {hasActiveFilters ? 'Matching Events' : 'Upcoming Events'}
            </h2>
            <span className="inline-flex items-center rounded-full bg-indigo-50 px-3 py-1 text-sm font-semibold text-indigo-700">
              {visibleEvents.length}{' '}
              {visibleEvents.length === 1 ? 'matching event' : 'matching events'}
            </span>
          </div>

          <ErrorMessage message={error} />

          {loading ? (
            <LoadingSpinner label="Fetching matching events..." />
          ) : visibleEvents.length === 0 && !error ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
              <p className="text-base font-semibold text-slate-800">
                No matching events found
              </p>
              <p className="mt-1 text-sm text-slate-500">
                {hasActiveFilters
                  ? 'Try adjusting or clearing your search and filter criteria.'
                  : 'There are no upcoming events available right now.'}
              </p>
              {hasActiveFilters && (
                <button
                  type="button"
                  onClick={handleClearFilters}
                  className="mt-4 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-500"
                >
                  Clear Filters
                </button>
              )}
            </div>
          ) : (
            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {visibleEvents.map((event) => (
                <EventCard
                  key={event.id}
                  event={event}
                  onBooked={handleCardBooked}
                />
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  )
}
