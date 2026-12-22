// High-risk payment. "It was me" needs a face check AND a one-time code.
import { useState } from 'react'
import FaceCheck from './FaceCheck'
import OtpForm from './OtpForm'

export default function Blocked({ photoConsent, onConfirmed, onDenied, onClose }) {
  const [step, setStep] = useState('ask') // ask | face | otp

  if (step === 'face') return <FaceCheck onPass={() => setStep('otp')} onHold={onClose} />
  if (step === 'otp') return <OtpForm onPass={onConfirmed} onFail={onClose} />

  return (
    <>
      <h2>Payment blocked</h2>
      <p>This payment looks very risky, so no money has moved.</p>
      {photoConsent && (
        <p className="notice">
          A security photo would be taken now, as you agreed at sign-up (simulated, no photo is taken).
        </p>
      )}
      <div className="row">
        <button onClick={() => setStep('face')}>It was me</button>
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
