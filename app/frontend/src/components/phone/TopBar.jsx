// The bar at the top of an inner screen, with a back button.
import { ArrowLeft } from 'lucide-react'

export default function TopBar({ title, onBack, children }) {
  return (
    <div className="topbar">
      <button className="icon" onClick={onBack} aria-label="Back">
        <ArrowLeft />
      </button>
      {title && <h1>{title}</h1>}
      {children}
    </div>
  )
}
