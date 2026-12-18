import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'

type Invoice = { id: number; reservation_id: number; amount: string; tax: string; total: string; paid: string; balance: string }

export function Billing() {
  const [rows, setRows] = useState<Invoice[]>([])
  const [sel, setSel] = useState<Invoice | null>(null)
  const [amount, setAmount] = useState('')
  const [method, setMethod] = useState('card')
  const [error, setError] = useState('')
  const [onlyDue, setOnlyDue] = useState(false)
  const load = useCallback(() => api<Invoice[]>('/invoices').then(setRows).catch(e => setError(e.message)), [])
  useEffect(() => { load() }, [load])

  const pay = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!sel) return
    setError('')
    try {
      await api('/payments', 'POST', { invoice_id: sel.id, amount: Number(amount), method })
      setSel(null)
      await load()
    } catch (err) { setError((err as Error).message) }
  }
  const shown = rows.filter(r => !onlyDue || Number(r.balance) > 0).slice(0, 100)
  return (
    <>
      <h2>Billing & payments</h2>
      {error && <div className="error">{error}</div>}
      {sel && (
        <form className="bar" onSubmit={pay}>
          <label>Invoice #{sel.id} amount
            <input type="number" step="0.01" min="0.01" value={amount} onChange={e => setAmount(e.target.value)} required />
          </label>
          <label>Method
            <select value={method} onChange={e => setMethod(e.target.value)}>
              <option>card</option><option>cash</option><option>upi</option>
            </select>
          </label>
          <button>Record payment</button>
          <button type="button" className="ghost" onClick={() => setSel(null)}>Cancel</button>
        </form>
      )}
      <p><label><input type="checkbox" checked={onlyDue} onChange={e => setOnlyDue(e.target.checked)} /> Unpaid only</label></p>
      <table>
        <thead><tr><th>Invoice</th><th>Reservation</th><th>Amount</th><th>Tax</th><th>Total</th><th>Paid</th><th>Balance</th><th /></tr></thead>
        <tbody>{shown.map(r => (
          <tr key={r.id}>
            <td>#{r.id}</td><td>#{r.reservation_id}</td><td>{r.amount}</td><td>{r.tax}</td><td>{r.total}</td><td>{r.paid}</td><td>{r.balance}</td>
            <td>{Number(r.balance) > 0 && <button onClick={() => { setSel(r); setAmount(String(r.balance)) }}>Pay</button>}</td>
          </tr>
        ))}</tbody>
      </table>
    </>
  )
}
