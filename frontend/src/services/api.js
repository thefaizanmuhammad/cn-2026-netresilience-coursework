// Use paths such as "/auth/me". The browser manages the HttpOnly cookie.
export async function request(path, { method = 'GET', body, signal } = {}) {
  const response = await fetch('/api/v1' + path, {
    method,
    signal: signal ?? AbortSignal.timeout(15000),
    credentials: 'same-origin',
    headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

  const result = await response.json().catch(() => null)
  if (!response.ok || !result?.ok) {
    const error = new Error(result?.error?.message || 'Unexpected API response.')
    error.status = response.status
    error.details = result?.error?.details
    throw error
  }
  return result.data
}
