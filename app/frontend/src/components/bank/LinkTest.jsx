// Type a link and see what the phishing scanner says. The link is never opened.
import { useState } from 'react'
import { send } from '../../backend'

export default function LinkTest() {
  const [url, setUrl] = useState('http://192.0.2.10/demobank-login')
  const [answer, setAnswer] = useState('')

  async function submit(event) {
    event.preventDefault()
    setAnswer('Checking...')
    try {
      const r = await send('check-url', { url })
      setAnswer(`${r.action.toUpperCase()} (score ${r.score}) ${r.reasons.join(', ')}`)
    } catch (problem) {
      setAnswer(problem.message)
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>Link scanner</h2>
      <label>
        Link (treated as text only)
        <input value={url} onChange={(e) => setUrl(e.target.value)} />
      </label>
      <button>Check link</button>
      {answer && <p className="notice">{answer}</p>}
    </form>
  )
}
