// One-time code box. The code is shown on screen because no SMS is really sent.
import { useState } from 'react'
import { OTP } from '../dummyData'

export default function OtpForm({ onPass, onFail }) {
  const [code, setCode] = useState('')

  function submit(event) {
    event.preventDefault()
    if (code === OTP) onPass()
    else onFail()
  }

  return (
    <form onSubmit={submit}>
      <p className="notice">Simulated SMS: your code is {OTP}. A wrong code holds the payment.</p>
      <label>
        One-time code
        <input value={code} onChange={(e) => setCode(e.target.value)} inputMode="numeric" />
      </label>
      <button>Confirm code</button>
    </form>
  )
}
