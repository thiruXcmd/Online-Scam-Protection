// A small inbox to show the link scanner. Links are plain text and buttons,
// never real <a> links, so nothing is ever visited.
import { useState } from 'react'
import { MESSAGES } from '../dummyData'

const RESULT = {
  open: 'Looks safe. Opened (simulated).',
  warn: 'Warning: this link looks suspicious.',
  block: 'Blocked: this link is dangerous and will not open.',
}

export default function Messages({ protect, onWarnedOpen }) {
  const [tapped, setTapped] = useState(null)
  const [continued, setContinued] = useState(false)

  function tap(message) {
    setTapped(message.id)
    setContinued(false)
  }

  return (
    <section className="card">
      <h2>Messages</h2>
      <p className="muted">
        Active Protection is {protect ? 'on' : 'off'}. Only links inside this app can be scanned.
      </p>
      {MESSAGES.map((m) => (
        <div key={m.id} className="message">
          <p>
            <strong>{m.from}:</strong> {m.text}
          </p>
          <button className="link" onClick={() => tap(m)}>
            {m.link}
          </button>
          {tapped === m.id && !protect && <p className="notice">Opened without scanning (simulated).</p>}
          {tapped === m.id && protect && (
            <div className="notice">
              <p>{RESULT[m.verdict]}</p>
              {m.verdict === 'warn' && !continued && (
                <button
                  className="secondary"
                  onClick={() => {
                    setContinued(true)
                    onWarnedOpen()
                  }}
                >
                  Open anyway
                </button>
              )}
              {continued && <p>Opened (simulated). Your next payment will be checked harder.</p>}
            </div>
          )}
        </div>
      ))}
    </section>
  )
}
