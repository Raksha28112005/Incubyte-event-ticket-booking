import api from './api'

export async function fetchMyBookings() {
  const response = await api.get('/api/bookings/me')
  return response.data
}

export async function bookEventTickets(eventId, tickets) {
  const response = await api.post(`/api/events/${eventId}/book`, { tickets })
  return response.data
}

export async function cancelBooking(bookingId) {
  const response = await api.post(`/api/bookings/${bookingId}/cancel`)
  return response.data
}
