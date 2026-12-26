// High-risk payment. "It was me" proves nothing by itself: the backend then asks for the face
// check and a one-time code (without a face set up: only the code). The "It wasn't me" button is
// in PaymentStatus.jsx, because it must stay available during those checks.
export default function Blocked({ busy, onMe }) {
  return (
    <>
      <h1>We stopped this payment</h1>
      <p>It does not look like your usual payments. No money has moved. Did you make it yourself?</p>
      <p className="notice">
        Did someone on the phone or in a chat tell you to pay? Then it is probably a scam. Banks and the police never
        ask you to move money.
      </p>
      <button className="wide" disabled={busy} onClick={onMe}>
        It was me
      </button>
    </>
  )
}
