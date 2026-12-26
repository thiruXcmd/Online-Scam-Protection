// The situation of the next payment. A real phone would report these itself.
import { CITIES, DEMO_PIN, DEVICES } from '../../dummyData'

export default function Simulation({ simulation, onChange, location }) {
  const set = (key) => (event) => onChange({ ...simulation, [key]: event.target.value })
  return (
    <section className="card">
      <h2>Simulate the next payment</h2>
      <div className="two">
        <label>
          Paying from
          <select value={simulation.device} onChange={set('device')}>
            {DEVICES.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          In the city
          <select value={location ? simulation.city : ''} onChange={set('city')} disabled={!location}>
            {!location && <option value="">Not shared by the user</option>}
            {CITIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
      </div>
      <p className="muted">The demo PIN is {DEMO_PIN}, unless it was changed after a freeze.</p>
    </section>
  )
}
