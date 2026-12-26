// Calls to the Python backend (app/server.py). Every screen uses this file.
async function call(path, options) {
  let response
  try {
    response = await fetch(`/api/${path}`, options)
  } catch {
    throw new Error('Cannot reach the app.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    throw new Error(data?.message ?? 'The Python backend is not answering. Start it: python -m app.server')
  }
  return data
}

// Ask for data, for example get('dashboard').
export function get(path) {
  return call(path)
}

// Send data, for example send('decide', { amount: 500, ... }), or a camera picture (a Blob).
export function send(path, body) {
  const isPicture = body instanceof Blob
  return call(path, {
    method: 'POST',
    headers: { 'X-Demo': '1', 'Content-Type': isPicture ? 'image/jpeg' : 'application/json' }, // refused without X-Demo
    body: isPicture ? body : JSON.stringify(body),
  })
}
