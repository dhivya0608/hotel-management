import { useEffect, useState } from 'react'
import { api } from '../api'
import { CrudPage } from './CrudPage'

type Guest = { id: number; name: string }
type Room = { id: number; number: string; type: string }

function useLookups() {
  const [guests, setGuests] = useState<Guest[]>([])
  const [rooms, setRooms] = useState<Room[]>([])
  useEffect(() => {
    api<Guest[]>('/guests').then(setGuests).catch(() => {})
    api<Room[]>('/rooms').then(setRooms).catch(() => {})
  }, [])
  return {
    guestOptions: guests.map(g => ({ value: g.id, label: `${g.name} (#${g.id})` })),
    roomOptions: rooms.map(r => ({ value: r.id, label: `${r.number} - ${r.type}` })),
    guestName: (id: number) => guests.find(g => g.id === id)?.name ?? id,
    roomNo: (id: number) => rooms.find(r => r.id === id)?.number ?? id,
  }
}

export const Guests = () => (
  <CrudPage key="guests" title="Guests" path="/guests" columns={['name', 'email', 'phone', 'country']}
    fields={[{ key: 'name', label: 'Name' }, { key: 'email', label: 'Email', type: 'email' },
      { key: 'phone', label: 'Phone' }, { key: 'country', label: 'Country' }]} />
)

export const Rooms = () => (
  <CrudPage key="rooms" title="Rooms" path="/rooms" columns={['number', 'type', 'price', 'status']}
    fields={[{ key: 'number', label: 'Number' },
      { key: 'type', label: 'Type', options: ['standard', 'deluxe', 'suite'] },
      { key: 'price', label: 'Price / night', type: 'number', numeric: true },
      { key: 'status', label: 'Status', options: ['available', 'occupied', 'dirty', 'maintenance'] }]} />
)

export function Housekeeping() {
  const { roomOptions, roomNo } = useLookups()
  return (
    <CrudPage key="hk" title="Housekeeping" path="/housekeeping" columns={['room_id', 'assigned_to', 'notes', 'status']}
      render={{ room_id: roomNo }}
      fields={[{ key: 'room_id', label: 'Room', options: roomOptions, numeric: true },
        { key: 'assigned_to', label: 'Assigned to' }, { key: 'notes', label: 'Notes' },
        { key: 'status', label: 'Status', options: ['pending', 'in_progress', 'done'] }]} />
  )
}

export function Reservations() {
  const { guestOptions, roomOptions, guestName, roomNo } = useLookups()
  return (
    <CrudPage key="res" title="Reservations" path="/reservations" canDelete={false}
      canEdit={r => r.status === 'booked'}
      columns={['guest_id', 'room_id', 'check_in', 'check_out', 'source', 'status']}
      render={{ guest_id: guestName, room_id: roomNo }}
      fields={[{ key: 'guest_id', label: 'Guest', options: guestOptions, numeric: true },
        { key: 'room_id', label: 'Room', options: roomOptions, numeric: true },
        { key: 'check_in', label: 'Check-in', type: 'date' }, { key: 'check_out', label: 'Check-out', type: 'date' },
        { key: 'source', label: 'Source', options: ['direct', 'website', 'agent', 'ota'] }]}
      actions={(r, run) => {
        const go = (a: string) => run(() => api(`/reservations/${r.id}/${a}`, 'POST'))
        if (r.status === 'booked') return <>
          <button onClick={() => go('check-in')}>Check in</button>
          <button className="danger" onClick={() => confirm('Cancel this reservation?') && go('cancel')}>Cancel</button>
        </>
        if (r.status === 'checked_in') return <button onClick={() => go('check-out')}>Check out</button>
        return null
      }} />
  )
}
