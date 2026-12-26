// The location consent choice, used by both sign-up and the profile page.
export default function ConsentBoxes({ location, onChange }) {
  return (
    <label className="check">
      <input type="checkbox" checked={location} onChange={(e) => onChange(e.target.checked)} />
      <span>
        Use my rough location when I open the app and when I pay. No background tracking. Location data is deleted
        after 30 days.
      </span>
    </label>
  )
}
