const BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export async function api<T = unknown>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const res = await fetch(`${BASE}/api${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${localStorage.getItem('token') ?? ''}`,
      ...(body !== undefined && { 'Content-Type': 'application/json' }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (res.status === 401) {
    localStorage.removeItem('token')
    location.href = '/login'
  }
  if (!res.ok) {
    const e = await res.json().catch(() => ({}))
    throw new Error(Array.isArray(e.detail) ? e.detail.map((d: { msg: string }) => d.msg).join(', ') : e.detail ?? res.statusText)
  }
  return (res.status === 204 ? null : await res.json()) as T
}

export async function login(email: string, password: string) {
  const res = await fetch(`${BASE}/api/auth/login`, {
    method: 'POST',
    body: new URLSearchParams({ username: email, password }),
  })
  debugger
  if (!res.ok) throw new Error((await res.json()).detail)
  localStorage.setItem('token', (await res.json()).access_token)
}
