// Full-screen PIN entry with its own keys. The keyboard works too.
// onSubmit(pin) may fail; then the message is shown and the PIN is cleared.
import { Check, Delete } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import TopBar from './TopBar'

const LENGTH = 4
const KEYS = ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'back', '0', 'ok']

export default function PinPad({ title, onBack, onSubmit, children }) {
  const [pin, setPin] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function press(key) {
    if (busy) return
    if (key === 'back') return setPin(pin.slice(0, -1))
    if (key !== 'ok') return pin.length < LENGTH && setPin(pin + key)
    if (pin.length < LENGTH) return
    setBusy(true)
    setError('')
    try {
      await onSubmit(pin)
    } catch (problem) {
      setError(problem.message)
    }
    setPin('')
    setBusy(false)
  }

  // The keyboard listener is added once, so it reads the newest press() from here.
  const latest = useRef(press)
  useEffect(() => {
    latest.current = press
  })
  useEffect(() => {
    function onKey(event) {
      if (event.target.closest('input, select, button')) return // typing somewhere else
      if (/^\d$/.test(event.key)) latest.current(event.key)
      else if (event.key === 'Backspace') latest.current('back')
      else if (event.key === 'Enter') latest.current('ok')
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  return (
    <div className="screen with-foot">
      <TopBar onBack={onBack} />
      <div className="centered-block">
        {children}
        <h1>{title}</h1>
        <div className="dots" role="status" aria-label={`${pin.length} of ${LENGTH} digits typed`}>
          {Array.from({ length: LENGTH }, (_, i) => (
            <span key={i} className={i < pin.length ? 'full' : ''} />
          ))}
        </div>
        <p role="alert" className="bad">
          {error}
        </p>
        {busy && <p className="muted">Checking...</p>}
      </div>
      <div className="foot">
        <p className="muted center">Never tell anyone your PIN. You never need it to receive money.</p>
        <div className="keys">
          {KEYS.map((key) => (
            // onMouseDown keeps the focus where it is, so the keyboard goes on working after a click
            <button
              key={key}
              type="button"
              className={key === 'ok' ? 'ok' : ''}
              aria-label={{ back: 'Delete digit', ok: 'Confirm PIN' }[key]}
              disabled={busy || (key === 'ok' && pin.length < LENGTH)}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => press(key)}
            >
              {key === 'back' ? <Delete /> : key === 'ok' ? <Check /> : key}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
