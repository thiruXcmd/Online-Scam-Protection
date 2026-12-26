// Small helpers to write money, dates and the log's codes the same way on every screen.
export function rupees(amount) {
  const digits = Number.isInteger(amount) ? 0 : 2
  return `₹${amount.toLocaleString('en-IN', { minimumFractionDigits: digits, maximumFractionDigits: digits })}`
}

export function when(time) {
  return new Date(time).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

export const STATUS = {
  approved: 'Paid',
  waiting: 'Waiting for you',
  held: 'On hold, not paid',
  frozen: 'Stopped, not paid',
  cancelled: 'Cancelled',
}

// Columns of the decision log that are 1 for "yes", with the words to show.
const SIGNS = {
  new_receiver: 'new receiver',
  new_device: 'new device',
  away_from_home: 'away from home',
  new_city: 'new city',
  new_country: 'new country',
  impossible_travel: 'impossible travel',
  travel_mode: 'travel mode on',
}

export function signs(payment) {
  const found = Object.keys(SIGNS).filter((name) => payment[name] === 1).map((name) => SIGNS[name])
  // Without location the location signs are unknown, which is not the same as "none".
  if (!payment.location_shared) found.push('location not shared')
  else if (payment.new_city === null) found.push('location data deleted') // too old, see app/decision_log.py
  return found.join(', ') || 'none'
}

// Results of the face checks of a payment, e.g. "not_live, ok" -> "not live, ok".
export function faceResult(payment) {
  return payment.face_result?.replaceAll('_', ' ') ?? 'none'
}
