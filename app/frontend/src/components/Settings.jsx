// Active Protection, travel mode and consent choices.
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
      <label className="check">
        <input type="checkbox" checked={settings.travelMode} onChange={(e) => set('travelMode', e.target.checked)} />
        <span>Travel mode: between these dates, another city is not treated as suspicious.</span>
      </label>
      {settings.travelMode && (
        <div className="row">
          <label>
            From
            <input type="date" value={settings.from} onChange={(e) => set('from', e.target.value)} />
          </label>
          <label>
            To
            <input type="date" value={settings.to} onChange={(e) => set('to', e.target.value)} />
          </label>
        </div>
      )}
      <h2>Privacy</h2>
      <ConsentBoxes consent={consent} onChange={onConsent} />
    </section>
  )
}
