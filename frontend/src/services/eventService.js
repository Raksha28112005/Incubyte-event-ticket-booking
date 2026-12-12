import api from './api'

export async function fetchUpcomingEvents() {
  const response = await api.get('/api/events')
  return response.data
}

export async function searchEvents(filters = {}) {
  const params = {}

  if (filters.search?.trim()) params.search = filters.search.trim()
  if (filters.name?.trim()) params.name = filters.name.trim()
  if (filters.venue?.trim()) params.venue = filters.venue.trim()
  if (filters.category?.trim()) params.category = filters.category.trim()
  if (filters.start_date) params.start_date = filters.start_date
  if (filters.end_date) params.end_date = filters.end_date
  if (filters.min_price !== '' && filters.min_price !== undefined && filters.min_price !== null) {
    params.min_price = Number(filters.min_price)
  }
  if (filters.max_price !== '' && filters.max_price !== undefined && filters.max_price !== null) {
    params.max_price = Number(filters.max_price)
  }

  const response = await api.get('/api/events/search', { params })
  return response.data
}

export async function fetchEventById(eventId) {
  const response = await api.get(`/api/events/${eventId}`)
  return response.data
}

export async function createEvent(payload) {
  const response = await api.post('/api/events', payload)
  return response.data
}

export async function updateEvent(eventId, payload) {
  const response = await api.put(`/api/events/${eventId}`, payload)
  return response.data
}

export async function deleteEvent(eventId) {
  const response = await api.delete(`/api/events/${eventId}`)
  return response.data
}

export async function addEventSeats(eventId, seats) {
  const response = await api.post(`/api/events/${eventId}/add-seats`, { seats })
  return response.data
}
