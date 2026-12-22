export interface Reservation {
  id: number
  start: string
  end: string
}

export async function reserve(toolId: number, start: string, end: string): Promise<Reservation> {
  const query = new URLSearchParams({ start, end })
  const response = await fetch(`/tools/${toolId}/reservations?${query}`, { method: 'POST' })
  if (response.status === 409) throw new Error('Someone else has the tool then. Pick other days.')
  if (!response.ok) throw new Error('The reservation failed. Try again.')
  return response.json()
}
