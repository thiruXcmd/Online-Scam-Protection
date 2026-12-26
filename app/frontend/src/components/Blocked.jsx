// High-risk payment. "It was me" proves nothing by itself: the backend then asks for
// the face check and a one-time code (without a face set up: the code and the PIN). The "It wasn't me" button is in Pay.jsx, because it
// must stay available during that check.
export default function Blocked({ busy, onMe }) {
  return (
    <>
      <h2>Payment blocked</h2>
      <p>This payment looks very risky, so no money has moved. Was this you?</p>
      <p>
        <button disabled={busy} onClick={onMe}>
          It was me
        </button>
      </p>
    </>
  )
}
