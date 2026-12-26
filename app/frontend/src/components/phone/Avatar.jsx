// Round picture of a receiver: an icon for a bill, otherwise the first letter of the name.
import { Droplet, Smartphone, Wifi, Zap } from 'lucide-react'

const ICONS = { power: Zap, phone: Smartphone, water: Droplet, wifi: Wifi }

export default function Avatar({ person, large }) {
  const Icon = ICONS[person.icon]
  return (
    <span className={`avatar tint-${person.tint ?? 0} ${large ? 'large' : ''}`} aria-hidden="true">
      {Icon ? <Icon /> : person.name[0].toUpperCase()}
    </span>
  )
}
