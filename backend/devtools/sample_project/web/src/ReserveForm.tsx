import { useState, type FormEvent } from 'react'

import { reserve } from './api'

export default function ReserveForm({ toolId }: { toolId: number }) {
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [message, setMessage] = useState('')

  async function submit(event: FormEvent) {
    event.preventDefault()
    try {
      await reserve(toolId, start, end)
      setMessage('Reserved.')
    } catch (error) {
      setMessage((error as Error).message)
    }
  }

  return (
    <form onSubmit={submit}>
      <input type="date" value={start} onChange={(e) => setStart(e.target.value)} required />
      <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} required />
      <button>Reserve</button>
      <p role="status">{message}</p>
    </form>
  )
}
