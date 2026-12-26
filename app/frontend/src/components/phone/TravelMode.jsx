// Travel mode: the user gives the dates of a trip. The backend keeps them and checks for
// every payment whether today is a travel day.
import { useState } from 'react'
import { send } from '../../backend'

export default function TravelMode({ travel, onRefresh }) {
  const [from, setFrom] = useState(travel.from ?? '')
  const [to, setTo] = useState(travel.to ?? '')
  const [error, setError] = useState('')

  async function save(first, last) {
    setError('')
    try {
      await send('travel-mode', { from: first, to: last })
      await onRefresh()
    } catch (problem) {
      setError(problem.message)
    }
  }

  let state = 'Travel mode is off.'
  if (travel.active) state = `Travel mode is on until ${travel.to}.`
  else if (travel.from) state = `Travel mode is set for ${travel.from} to ${travel.to}. It is not on today.`

  return (
    <form
      className="card"
      onSubmit={(event) => {
        event.preventDefault()
        save(from, to)
      }}
    >
      <h2>Travel mode</h2>
      <p>On these days, paying from another city is less suspicious. A new phone still is.</p>
      <p className="notice">{state}</p>
      <div className="row">
        <label>
          First day
          <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} required />
        </label>
        <label>
          Last day
          <input type="date" value={to} onChange={(e) => setTo(e.target.value)} required />
        </label>
      </div>
      {error && <p className="notice">{error}</p>}
      <div className="row">
        <button>Save dates</button>
        {travel.from && (
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setFrom('')
              setTo('')
              save(null, null)
            }}
          >
            Turn off
          </button>
        )}
      </div>
    </form>
  )
}
