const CATEGORY_OPTIONS = [
  { value: '', label: 'All Categories' },
  { value: 'conference', label: 'Conference' },
  { value: 'concert', label: 'Concert' },
  { value: 'sports', label: 'Sports' },
  { value: 'theatre', label: 'Theatre' },
  { value: 'workshop', label: 'Workshop' },
]

export default function EventFilterBar({
  filters,
  onChange,
  onApply,
  onClear,
  loading,
  hasActiveFilters,
}) {
  const handleFieldChange = (field) => (event) => {
    onChange({
      ...filters,
      [field]: event.target.value,
    })
  }

  const handleSubmit = (event) => {
    event.preventDefault()
    onApply()
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Search &amp; Filter Events
          </h2>
          <p className="text-xs text-slate-500">
            Narrow upcoming events by keyword, name, venue, category, dates, or price.
          </p>
        </div>
        {hasActiveFilters && (
          <span className="inline-flex items-center rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700">
            Filters active
          </span>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="sm:col-span-2 lg:col-span-2">
          <label
            htmlFor="filter-search"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Search (Keyword / Description)
          </label>
          <input
            id="filter-search"
            name="search"
            type="text"
            value={filters.search}
            onChange={handleFieldChange('search')}
            placeholder="Search by keyword, artist, or topic..."
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label
            htmlFor="filter-name"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Event Name
          </label>
          <input
            id="filter-name"
            name="name"
            type="text"
            value={filters.name}
            onChange={handleFieldChange('name')}
            placeholder="e.g. Cloud Summit"
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label
            htmlFor="filter-venue"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Venue
          </label>
          <input
            id="filter-venue"
            name="venue"
            type="text"
            value={filters.venue}
            onChange={handleFieldChange('venue')}
            placeholder="e.g. Mumbai"
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label
            htmlFor="filter-category"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Category
          </label>
          <select
            id="filter-category"
            name="category"
            value={filters.category}
            onChange={handleFieldChange('category')}
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          >
            {CATEGORY_OPTIONS.map((opt) => (
              <option key={opt.value || 'all'} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="filter-start-date"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            Start Date
          </label>
          <input
            id="filter-start-date"
            name="start_date"
            type="date"
            value={filters.start_date}
            onChange={handleFieldChange('start_date')}
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div>
          <label
            htmlFor="filter-end-date"
            className="block text-xs font-medium uppercase tracking-wide text-slate-500"
          >
            End Date
          </label>
          <input
            id="filter-end-date"
            name="end_date"
            type="date"
            value={filters.end_date}
            onChange={handleFieldChange('end_date')}
            disabled={loading}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label
              htmlFor="filter-min-price"
              className="block text-xs font-medium uppercase tracking-wide text-slate-500"
            >
              Min Price ($)
            </label>
            <input
              id="filter-min-price"
              name="min_price"
              type="number"
              min="0"
              step="0.01"
              value={filters.min_price}
              onChange={handleFieldChange('min_price')}
              placeholder="0"
              disabled={loading}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
            />
          </div>

          <div>
            <label
              htmlFor="filter-max-price"
              className="block text-xs font-medium uppercase tracking-wide text-slate-500"
            >
              Max Price ($)
            </label>
            <input
              id="filter-max-price"
              name="max_price"
              type="number"
              min="0"
              step="0.01"
              value={filters.max_price}
              onChange={handleFieldChange('max_price')}
              placeholder="500"
              disabled={loading}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm transition focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200 disabled:bg-slate-50"
            />
          </div>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-end gap-3 border-t border-slate-100 pt-4">
        <button
          type="button"
          onClick={onClear}
          disabled={loading}
          className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          Clear Filters
        </button>
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 px-5 py-2 text-sm font-semibold text-white shadow-xs transition hover:from-indigo-500 hover:to-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? 'Searching...' : 'Apply Filters'}
        </button>
      </div>
    </form>
  )
}
