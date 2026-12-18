import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, NavLink, Outlet, Route, Routes } from 'react-router-dom'
import { Login } from './pages/Login'
import { Dashboard } from './pages/Dashboard'
import { Billing } from './pages/Billing'
import { Guests, Housekeeping, Reservations, Rooms } from './pages/Resources'
import './index.css'

const links = [['/', 'Dashboard'], ['/guests', 'Guests'], ['/rooms', 'Rooms'], ['/reservations', 'Reservations'], ['/billing', 'Billing'], ['/housekeeping', 'Housekeeping']]

function Layout() {
  if (!localStorage.getItem('token')) return <Navigate to="/login" replace />
  return (
    <div className="layout">
      <aside>
        <h1>StayDesk</h1>
        {links.map(([to, label]) => <NavLink key={to} to={to} end>{label}</NavLink>)}
        <button onClick={() => { localStorage.removeItem('token'); location.href = '/login' }}>Log out</button>
      </aside>
      <main><Outlet /></main>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/guests" element={<Guests />} />
          <Route path="/rooms" element={<Rooms />} />
          <Route path="/reservations" element={<Reservations />} />
          <Route path="/billing" element={<Billing />} />
          <Route path="/housekeeping" element={<Housekeeping />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)
