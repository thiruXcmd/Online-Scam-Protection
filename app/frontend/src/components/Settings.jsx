// Active Protection and consent choices. Travel mode has its own card (TravelMode.jsx).
import ConsentBoxes from './ConsentBoxes'

export default function Settings({ settings, onChange, consent, onConsent }) {
  const set = (key, value) => onChange({ ...settings, [key]: value })

  return (
    <section className="card">
      <h2>Settings</h2>
      <label className="check">
        <input
          type="checkbox"
          checked={settings.activeProtection}
          onChange={(e) => set('activeProtection', e.target.checked)}
        />
        <span>Active Protection: scan every link tapped in this app. Links in other apps are not seen.</span>
      </label>
      {!settings.activeProtection && (
        <p className="notice">
          Links now open without a check, and a payment after a bad link is not checked harder. Be careful if someone
          asked you to turn this off: scammers do that.
        </p>
      )}
      <h2>Privacy</h2>
      <ConsentBoxes consent={consent} onChange={onConsent} />
    </section>
  )
}
