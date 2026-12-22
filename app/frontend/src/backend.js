// Calls to the real Python backend (app/server.py). api.js is still the fake one
// used by the payment screens; this file is the real one.
export async function send(path, body) {
  const headers = { 'X-Demo': '1' } // the backend refuses POSTs without it
  const isJson = body && !(body instanceof Blob) && !(body instanceof FormData)
  if (isJson) headers['Content-Type'] = 'application/json'

  let response
  try {
    response = await fetch(`/api/${path}`, { method: 'POST', headers, body: isJson ? JSON.stringify(body) : body })
  } catch {
    throw new Error('Cannot reach the app.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    throw new Error(data?.message ?? 'The Python backend is not answering. Start it: python -m app.server')
  }
  return data
}
