import { useEffect, useState } from 'react'
import { api } from '../api'

type Stats = { guests: number; rooms: Record<string, number>; occupancy_pct: number; revenue: string; outstanding: string; pending_tasks: number }
const money = (v: string) => '₹' + Number(v).toLocaleString('en-IN')

export function Dashboard() {
  const [s, setS] = useState<Stats>()
  const [error, setError] = useState('')
  useEffect(() => { api<Stats>('/dashboard').then(setS).catch(e => setError(e.message)) }, [])
  if (error) return <div className="error">{error}</div>
  if (!s) return <p>Loading…</p>
  const cards: [string, string | number][] = [
    ['Occupancy', s.occupancy_pct + '%'], ['Available rooms', s.rooms.available ?? 0],
    ['Occupied rooms', s.rooms.occupied ?? 0], ['Dirty rooms', s.rooms.dirty ?? 0],
    ['Guests', s.guests], ['Revenue collected', money(s.revenue)],
    ['Outstanding', money(s.outstanding)], ['Open housekeeping', s.pending_tasks],
  ]
  return (
    <>
      <h2>Dashboard</h2>
      <div className="cards">{cards.map(([k, v]) => <div className="card" key={k}>{k}<b>{v}</b></div>)}</div>
    </>
  )
}
