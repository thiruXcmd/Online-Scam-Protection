// Face set-up: the PIN, then 5 good pictures. The backend checks each picture at once and turns
// it into numbers. Only the encrypted average is saved, never a picture.
import { useEffect, useRef, useState } from 'react'
import { send } from '../../backend'
import { startCamera, stopCamera, takePicture } from '../../camera'

export default function EnrollCamera({ onDone }) {
  const video = useRef(null)
  const [pin, setPin] = useState('')
  const [setup, setSetup] = useState(null) // { session, needed } while the camera is on
  const [count, setCount] = useState(0)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  // Switch the camera off if this part of the screen is removed.
  useEffect(() => {
    const element = video.current
    return () => stopCamera(element)
  }, [])

  function close() {
    stopCamera(video.current)
    setSetup(null)
  }

  // Never keep the camera on when the user cannot see it (on small screens, the bank side).
  useEffect(() => {
    if (!setup) return
    const timer = setInterval(() => {
      if (video.current.offsetParent === null) close()
    }, 300)
    return () => clearInterval(timer)
  }, [setup])

  async function open(event) {
    event.preventDefault()
    setBusy(true)
    setCount(0)
    setMessage('Getting ready. The first time takes a few seconds.')
    try {
      const reply = await send('enroll-face/start', { pin })
      await startCamera(video.current)
      setSetup(reply)
      setMessage('Look at the camera in good light and take the first picture.')
    } catch (problem) {
      setMessage(problem.message)
    }
    setPin('')
    setBusy(false)
  }

  async function take() {
    setBusy(true)
    try {
      const reply = await send(`enroll-face/${setup.session}/picture`, await takePicture(video.current))
      setCount(reply.count)
      setMessage(reply.message)
      if (reply.done) {
        close()
        await onDone()
      }
    } catch (problem) {
      close()
      setMessage(problem.message)
    }
    setBusy(false)
  }

  return (
    <div>
      <video ref={video} className="camera" muted playsInline hidden={!setup} />
      {message && (
        <p className="notice" role="status">
          {message}
        </p>
      )}
      {setup ? (
        <div className="row">
          <button type="button" onClick={take} disabled={busy}>
            {busy ? 'Checking...' : `Take picture ${Math.min(count + 1, setup.needed)} of ${setup.needed}`}
          </button>
          <button type="button" className="secondary" disabled={busy} onClick={() => { close(); setMessage('Cancelled. Nothing was changed.') }}>
            Cancel
          </button>
        </div>
      ) : (
        <form onSubmit={open}>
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
          <p className="muted">Demo: the PIN is shown on the bank side.</p>
          <button disabled={busy}>I agree, turn the camera on</button>
        </form>
      )}
    </div>
  )
}
