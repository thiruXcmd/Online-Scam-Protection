// The location consent choice, used by both sign-up and settings.
export default function ConsentBoxes({ consent, onChange }) {
  return (
    <label className="check">
      <input
        type="checkbox"
        checked={consent.location}
        onChange={() => onChange({ ...consent, location: !consent.location })}
      />
      <span>Use my rough location when I open the app and when I pay. No background tracking.
        Location data is deleted after 30 days.</span>
    </label>
  )
}
