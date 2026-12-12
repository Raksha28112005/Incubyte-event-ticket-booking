import { useState } from 'react'
import ErrorMessage from './ErrorMessage'

const CATEGORY_OPTIONS = ['conference', 'concert', 'sports', 'theatre', 'workshop']

function toLocalDateTimeInput(isoValue) {
  if (!isoValue) return ''
  const date = new Date(isoValue)
  if (Number.isNaN(date.getTime())) return ''
  const offsetMs = date.getTimezoneOffset() * 60000
  return new Date(date.getTime() - offsetMs).toISOString().slice(0, 16)
}

function buildInitialValues(initialEvent) {
  if (!initialEvent) {
    return {
      name: '',
      event_code: '',
      venue: '',
      category: 'conference',
      date_time: '',
      ticket_price: '',
      available_seats: '',
      description: '',
    }
  }
  return {
    name: initialEvent.name || '',
    event_code: initialEvent.event_code || '',
    venue: initialEvent.venue || '',
    category: initialEvent.category || 'conference',
    date_time: toLocalDateTimeInput(initialEvent.date_time),
    ticket_price: String(initialEvent.ticket_price ?? ''),
    available_seats: String(initialEvent.available_seats ?? ''),
    description: initialEvent.description || '',
  }
}

export default function AdminEventForm({
  initialEvent = null,
  submitting = false,
  onSubmit,
  onCancel,
}) {
  const isEditMode = Boolean(initialEvent)
  const [formValues, setFormValues] = useState(() => buildInitialValues(initialEvent))
  const [validationError, setValidationError] = useState('')

  const handleChange = (field) => (event) => {
    setFormValues((prev) => ({ ...prev, [field]: event.target.value }))
    setValidationError('')
  }

  const validate = () => {
    if (!formValues.name.trim()) return 'Event name is required.'
    if (!formValues.event_code.trim()) return 'Unique event code is required.'
    if (!formValues.venue.trim()) return 'Venue is required.'
    if (!formValues.category.trim()) return 'Category is required.'
    if (!formValues.date_time) return 'Event date and time are required.'

    const parsedDate = new Date(formValues.date_time)
    if (Number.isNaN(parsedDate.getTime())) {
      return 'Please enter a valid date and time.'
    }
    if (parsedDate.getTime() <= Date.now()) {
      return 'Event date and time must be in the future.'
    }

    const price = Number(formValues.ticket_price)
    if (formValues.ticket_price === '' || Number.isNaN(price) || price < 0) {
      return 'Ticket price must be 0 or greater.'
    }

    const seats = Number(formValues.available_seats)
    const minSeats = isEditMode ? 0 : 1
    if (
      formValues.available_seats === '' ||
      !Number.isInteger(seats) ||
      seats < minSeats
    ) {
      return isEditMode
        ? 'Available seats must be a non-negative whole number.'
        : 'Available seats must be a whole number of at least 1.'
    }
    return ''
  }

  const handleSubmit = async (submitEvent) => {
    submitEvent.preventDefault()
    const errorText = validate()
    if (errorText) {
      setValidationError(errorText)
      return
    }

    const payload = {
      name: formValues.name.trim(),
      event_code: formValues.event_code.trim(),
      venue: formValues.venue.trim(),
      category: formValues.category.trim(),
      date_time: new Date(formValues.date_time).toISOString(),
      ticket_price: Number(formValues.ticket_price),
      available_seats: Number(formValues.available_seats),
      description: formValues.description.trim(),
    }

    const didSucceed = await onSubmit(payload)
    if (didSucceed && !isEditMode) {
      setFormValues(buildInitialValues(null))
    }
  }

  const categoryChoices = CATEGORY_OPTIONS.includes(formValues.category)
    ? CATEGORY_OPTIONS
    : [formValues.category, ...CATEGORY_OPTIONS]

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-lg font-bold text-slate-900">
            {isEditMode
              ? `Edit Event: ${initialEvent.name}`
              : 'Create New Event'}
          </h2>
          <p className="text-xs text-slate-500">
            {isEditMode
              ? 'Update schedule, venue, pricing, or inventory details.'
              : 'Publish an upcoming event with a unique code and initial seat inventory.'}
          </p>
        </div>
        {isEditMode && onCancel && (
          <button
            type="button"
            onClick={onCancel}
            disabled={submitting}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Cancel Edit
          </button>
        )}
      </div>

      <ErrorMessage message={validationError} />

      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div>
          <label
            htmlFor="admin-event-name"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Event Name *
          </label>
          <input
            id="admin-event-name"
            type="text"
            required
            value={formValues.name}
            onChange={handleChange('name')}
            placeholder="Incubyte Tech Summit"
            disabled={submitting}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label
            htmlFor="admin-event-code"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Unique Event Code *
          </label>
          <input
            id="admin-event-code"
            type="text"
            required
            value={formValues.event_code}
            onChange={handleChange('event_code')}
            placeholder="EVT-2027-01"
            disabled={submitting}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 font-mono text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label
            htmlFor="admin-event-venue"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Venue *
          </label>
          <input
            id="admin-event-venue"
            type="text"
            required
            value={formValues.venue}
            onChange={handleChange('venue')}
            placeholder="Grand Convention Center"
            disabled={submitting}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label
            htmlFor="admin-event-category"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Category *
          </label>
          <select
            id="admin-event-category"
            value={formValues.category}
            onChange={handleChange('category')}
            disabled={submitting}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm capitalize focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          >
            {categoryChoices.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="admin-event-datetime"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Date &amp; Time *
          </label>
          <input
            id="admin-event-datetime"
            type="datetime-local"
            required
            value={formValues.date_time}
            onChange={handleChange('date_time')}
            disabled={submitting}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label
              htmlFor="admin-event-price"
              className="block text-xs font-medium uppercase tracking-wide text-slate-500"
            >
              Price ($) *
            </label>
            <input
              id="admin-event-price"
              type="number"
              min="0"
              step="0.01"
              required
              value={formValues.ticket_price}
              onChange={handleChange('ticket_price')}
              placeholder="49.99"
              disabled={submitting}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
            />
          </div>

          <div>
            <label
              htmlFor="admin-event-seats"
              className="block text-xs font-medium uppercase tracking-wide text-slate-500"
            >
              Seats *
            </label>
            <input
              id="admin-event-seats"
              type="number"
              min={isEditMode ? 0 : 1}
              step={1}
              required
              value={formValues.available_seats}
              onChange={handleChange('available_seats')}
              placeholder="100"
              disabled={submitting}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
            />
          </div>
        </div>

        <div className="sm:col-span-2 lg:col-span-3">
          <label
            htmlFor="admin-event-description"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Description (Optional)
          </label>
          <textarea
            id="admin-event-description"
            rows={2}
            maxLength={1000}
            value={formValues.description}
            onChange={handleChange('description')}
            placeholder="Brief summary of the event..."
            disabled={submitting}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>
      </div>

      <div className="mt-5 flex justify-end gap-3 border-t border-slate-100 pt-4">
        {isEditMode && onCancel && (
          <button
            type="button"
            onClick={onCancel}
            disabled={submitting}
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
          >
            Cancel
          </button>
        )}
        <button
          type="submit"
          disabled={submitting}
          className="rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 px-5 py-2 text-sm font-semibold text-white shadow-xs transition hover:from-indigo-500 hover:to-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting
            ? isEditMode
              ? 'Saving Changes...'
              : 'Creating Event...'
            : isEditMode
              ? 'Save Changes'
              : 'Create Event'}
        </button>
      </div>
    </form>
  )
}
