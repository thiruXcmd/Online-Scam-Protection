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

// Send data, for example send('decide', { amount: 500, ... }).
export function send(path, body) {
  return call(path, {
    method: 'POST',
    headers: { 'X-Demo': '1', 'Content-Type': 'application/json' }, // refused without X-Demo
    body: JSON.stringify(body),
  })
}
