// High-risk payment. "It was me" needs a one-time code.
import { useState } from 'react'
import OtpForm from './OtpForm'

export default function Blocked({ onConfirmed, onDenied, onClose }) {
  const [step, setStep] = useState('ask') // ask | otp

  if (step === 'otp') return <OtpForm onPass={onConfirmed} onFail={onClose} />

  return (
    <>
      <h2>Payment blocked</h2>
      <p>This payment looks very risky, so no money has moved.</p>
      <div className="row">
        <button onClick={() => setStep('otp')}>It was me</button>
        <button className="danger" onClick={onDenied}>
          It wasn't me
        </button>
        <button className="secondary" onClick={onClose}>
          Cancel payment
        </button>
      </div>
    </>
  )
}
