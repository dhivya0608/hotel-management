import { ReactNode, useCallback, useEffect, useState } from 'react'
import { api } from '../api'

type Row = Record<string, any> & { id: number }
type Option = { value: string | number; label: string }
export type Field = {
  key: string; label: string; type?: 'text' | 'email' | 'number' | 'date'
  options?: (string | Option)[]; numeric?: boolean
}
type Props = {
  title: string; path: string; fields: Field[]; columns: string[]
  canEdit?: (r: Row) => boolean; canDelete?: boolean
  actions?: (r: Row, run: (fn: () => Promise<unknown>) => void) => ReactNode
  render?: Record<string, (v: any) => ReactNode>
}

export function CrudPage({ title, path, fields, columns, canEdit = () => true, canDelete = true, actions, render }: Props) {
  const [rows, setRows] = useState<Row[]>([])
  const [form, setForm] = useState<Record<string, any>>({})
  const [editing, setEditing] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(0)

  const load = useCallback(() => api<Row[]>(path).then(setRows).catch(e => setError(e.message)), [path])
  useEffect(() => { load() }, [load])

  const run = async (fn: () => Promise<unknown>) => {
    setError('')
    try { await fn(); await load() } catch (e) { setError((e as Error).message) }
  }
  const reset = () => { setForm({}); setEditing(null) }
  const submit = (e: React.FormEvent) => {
    e.preventDefault()
    const body = Object.fromEntries(fields.map(f => {
      const v = form[f.key] ?? ''
      return [f.key, f.numeric ? Number(v) : v]
    }))
    run(async () => {
      await api(editing ? `${path}/${editing}` : path, editing ? 'PUT' : 'POST', body)
      reset()
    })
  }

  const filtered = rows.filter(r => columns.some(c => String(r[c] ?? '').toLowerCase().includes(search.toLowerCase())))
  const pages = Math.max(1, Math.ceil(filtered.length / 15))
  const current = Math.min(page, pages - 1)

  return (
    <>
      <h2>{title}</h2>
      {error && <div className="error">{error}</div>}
      <form className="bar" onSubmit={submit}>
        {fields.map(f => (
          <label key={f.key}>{f.label}
            {f.options ? (
              <select required value={form[f.key] ?? ''} onChange={e => setForm({ ...form, [f.key]: e.target.value })}>
                <option value="">Select…</option>
                {f.options.map(o => typeof o === 'string'
                  ? <option key={o}>{o}</option>
                  : <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            ) : (
              <input required={f.key !== 'notes'} type={f.type ?? 'text'} value={form[f.key] ?? ''}
                onChange={e => setForm({ ...form, [f.key]: e.target.value })} />
            )}
          </label>
        ))}
        <button>{editing ? 'Save' : 'Add'}</button>
        {editing && <button type="button" className="ghost" onClick={reset}>Cancel</button>}
      </form>
      <p><input placeholder="Search…" value={search} onChange={e => { setSearch(e.target.value); setPage(0) }} /></p>
      <table>
        <thead><tr>{columns.map(c => <th key={c}>{c.replace(/_/g, ' ')}</th>)}<th /></tr></thead>
        <tbody>
          {filtered.slice(current * 15, current * 15 + 15).map(r => (
            <tr key={r.id}>
              {columns.map(c => <td key={c}>{render?.[c] ? render[c](r[c]) : r[c]}</td>)}
              <td><div className="actions">
                {actions?.(r, run)}
                {canEdit(r) && <button className="ghost" onClick={() => { setEditing(r.id); setForm(r) }}>Edit</button>}
                {canDelete && <button className="danger" onClick={() => confirm('Delete this record?') && run(() => api(`${path}/${r.id}`, 'DELETE'))}>Delete</button>}
              </div></td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        <button className="ghost" disabled={current === 0} onClick={() => setPage(current - 1)}>Prev</button>
        {' '}Page {current + 1} of {pages}{' '}
        <button className="ghost" disabled={current >= pages - 1} onClick={() => setPage(current + 1)}>Next</button>
      </p>
    </>
  )
}
