// Profile card: set up, replace or delete the face data. Every change needs the PIN.
import { useState } from 'react'
import { send } from '../../backend'
import EnrollCamera from './EnrollCamera'
import FaceConsent from './FaceConsent'

export default function FaceSettings({ enrolled, onRefresh }) {
  const [open, setOpen] = useState('') // '' | 'camera' | 'delete'
  const [pin, setPin] = useState('')
  const [message, setMessage] = useState('')

  function show(part) {
    setMessage('')
    setOpen(part)
  }

  async function remove(event) {
    event.preventDefault()
    try {
      const reply = await send('delete-face', { pin })
      setOpen('')
      setMessage(reply.message)
      await onRefresh()
    } catch (problem) {
      setMessage(problem.message)
    }
    setPin('')
  }

  return (
    <section className="card">
      <h2>Face check</h2>
      <p>
        {enrolled
          ? 'Your face is set up. Risky payments ask for a face check first.'
          : 'Your face is not set up. Risky payments ask for a one-time code instead.'}
      </p>
      {message && (
        <p className="notice" role="status">
          {message}
        </p>
      )}
      {open === 'camera' && (
        <>
          <FaceConsent />
          <EnrollCamera
            onDone={async () => {
              setOpen('')
              setMessage('Your face is set up. The pictures were not saved.')
              await onRefresh()
            }}
          />
        </>
      )}
      {open === 'delete' && (
        <form onSubmit={remove}>
          <label>
            PIN
            <input
              type="password"
              value={pin}
              onChange={(e) => setPin(e.target.value)}
              inputMode="numeric"
              autoComplete="off"
              required
            />
          </label>
          <div className="row">
            <button className="danger">Delete my face data</button>
            <button type="button" className="secondary" onClick={() => show('')}>
              Keep it
            </button>
          </div>
        </form>
      )}
      {open === '' && (
        <div className="row">
          <button onClick={() => show('camera')}>{enrolled ? 'Replace my face data' : 'Set up face check'}</button>
          {enrolled && (
            <button className="danger" onClick={() => show('delete')}>
              Delete my face data
            </button>
          )}
        </div>
      )}
    </section>
  )
}
