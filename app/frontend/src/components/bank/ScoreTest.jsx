// Ask the trained fraud model for a risk score.
import { useState } from 'react'
import { send } from '../../backend'

export default function ScoreTest() {
  const [form, setForm] = useState({ amount: '42000', receiver: 'friend-1', history: '300', newDevice: false })
  const [answer, setAnswer] = useState('')
  const set = (key, value) => setForm({ ...form, [key]: value })

  async function submit(event) {
    event.preventDefault()
    setAnswer('Scoring...')
    try {
      const { score } = await send('score-transaction', form)
      setAnswer(`Risk score ${score.toFixed(2)}`)
    } catch (problem) {
      setAnswer(problem.message)
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>Fraud model</h2>
      <p className="muted">The past payments are made up (about Rs 42,000 a day to friend-0, 1 and 2).</p>
      <label>
        Amount (Rs)
        <input type="number" min="1" value={form.amount} onChange={(e) => set('amount', e.target.value)} />
      </label>
      <label>
        Receiver
        <input value={form.receiver} onChange={(e) => set('receiver', e.target.value)} />
      </label>
      <label>
        Number of earlier payments
        <input type="number" min="0" max="1000" value={form.history} onChange={(e) => set('history', e.target.value)} />
      </label>
      <label className="check">
        <input type="checkbox" checked={form.newDevice} onChange={(e) => set('newDevice', e.target.checked)} />
        <span>Paying from a new device</span>
      </label>
      <button>Get score</button>
      {answer && <p className="notice">{answer}</p>}
    </form>
  )
}
