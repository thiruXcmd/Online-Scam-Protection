// Scan a QR code. The browser sends camera pictures to the backend, which reads the code
// (app/qr.py). A code with a web link goes through the link scanner and is never really opened.
import { useEffect, useRef, useState } from 'react'
import { send } from '../../backend'
import { startCamera, stopCamera, takePicture } from '../../camera'
import { SAMPLE_CODES } from '../../dummyData'
import TopBar from './TopBar'

const pause = (ms) => new Promise((done) => setTimeout(done, ms))

export default function Scan({ onBack, onPay, onWarnedOpen }) {
  const video = useRef(null)
  const [round, setRound] = useState(0) // goes up to start scanning again
  const [found, setFound] = useState(null) // a code we cannot pay to: { kind, action, url, ... }
  const [message, setMessage] = useState('')

  function handle(code) {
    if (code.kind === 'pay') onPay(code.receiver, { codeName: code.name, amount: code.amount })
    else setFound(code)
  }
  // The scan loop runs for long, so it reads the newest handle() from here.
  const latest = useRef(handle)
  useEffect(() => {
    latest.current = handle
  })

  // Runs while this screen is open. Opening it is what turns the camera on; leaving turns it off.
  useEffect(() => {
    const element = video.current
    let active = true
    async function scan() {
      try {
        await startCamera(element)
        // Also stops when the phone is hidden (small screens can switch to the bank side).
        while (active && element.offsetParent !== null) {
          const code = await send('scan-qr', await takePicture(element))
          if (!active) return
          if (code.kind !== 'none') {
            stopCamera(element)
            return latest.current(code)
          }
          await pause(200)
        }
      } catch (problem) {
        if (active) setMessage(`The camera cannot be used (${problem.message}). Try an example below.`)
      }
      stopCamera(element)
    }
    const timer = setTimeout(scan) // a moment later, so React's double start in development opens it once
    return () => {
      active = false
      clearTimeout(timer)
      stopCamera(element)
    }
  }, [round])

  async function trySample(text) {
    try {
      const picture = await (await fetch(`/api/qr?text=${encodeURIComponent(text)}`)).blob()
      handle(await send('scan-qr', picture))
    } catch (problem) {
      setMessage(problem.message)
    }
  }

  if (found) {
    const link = found.kind === 'link'
    return (
      <div className="screen">
        <TopBar title="Scan QR" onBack={onBack} />
        <section className="card">
          <h2>
            {!link && 'This is not a payment code'}
            {link && { open: 'This code is a web link', warn: 'Suspicious link', block: 'Dangerous link stopped' }[found.action]}
          </h2>
          {link && (
            <>
              <p className="url">{found.url}</p>
              <p>A real payment code never sends you to a website.</p>
              {found.reasons.length > 0 && <p className="muted">Why: {found.reasons.join(', ')}</p>}
            </>
          )}
          <div className="stack">
            <button onClick={onBack}>Do not open</button>
            <button className="secondary" onClick={() => { setFound(null); setRound(round + 1) }}>
              Scan another code
            </button>
            {found.action === 'warn' && (
              <button className="link" onClick={() => { onWarnedOpen(found.url); onBack() }}>
                Open anyway (simulated)
              </button>
            )}
          </div>
        </section>
      </div>
    )
  }

  return (
    <div className="screen">
      <TopBar title="Scan QR" onBack={onBack} />
      <div className="viewfinder">
        <video ref={video} muted playsInline />
      </div>
      <p className="center">{message || 'Hold a payment code in front of the camera'}</p>
      <h2>No code at hand? Try an example</h2>
      <div className="row">
        {SAMPLE_CODES.map(({ name, text }) => (
          <button key={name} className="secondary" onClick={() => trySample(text)}>
            {name}
          </button>
        ))}
      </div>
    </div>
  )
}
