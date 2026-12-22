// The two consent choices, used by both sign-up and settings.
export default function ConsentBoxes({ consent, onChange }) {
  const toggle = (key) => onChange({ ...consent, [key]: !consent[key] })
  return (
    <>
      <label className="check">
        <input type="checkbox" checked={consent.location} onChange={() => toggle('location')} />
        <span>Use my rough location when I open the app and when I pay. No background tracking.</span>
      </label>
      <label className="check">
        <input type="checkbox" checked={consent.photo} onChange={() => toggle('photo')} />
        <span>
          Take a security photo if a high-risk payment is blocked. I will be told when it happens, and it
          is deleted after a limited time.
        </span>
      </label>
    </>
  )
}
