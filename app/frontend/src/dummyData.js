// ALL DATA IN THIS FILE IS FAKE. It only fills in the demo's people and choices: the balance,
// risk scores, link results and decisions come from the Python backend.

export const ME = { name: 'Demo user', id: 'you@demobank' }

// The first three are in the made-up earlier payments (app/bank.py), so the fraud model knows them.
// The others are new to the model. "tint" is one of the avatar colours in index.css.
export const PEOPLE = [
  { id: 'amma@demobank', name: 'Amma', tint: 1 },
  { id: 'grocer@demobank', name: 'Selvam Grocery', tint: 2 },
  { id: 'rent@demobank', name: 'House rent', tint: 3 },
  { id: 'ravi@demobank', name: 'Ravi Kumar', tint: 4 },
  { id: 'priya@demobank', name: 'Priya S', tint: 2 },
  { id: 'arjun@demobank', name: 'Arjun M', tint: 1 },
  { id: 'meena@demobank', name: 'Meena', tint: 3 },
  { id: 'karthik@demobank', name: 'Karthik', tint: 4 },
]

export const BILLS = [
  { id: 'electricity@demobank', name: 'Electricity', icon: 'power' },
  { id: 'mobile@demobank', name: 'Mobile', icon: 'phone' },
  { id: 'water@demobank', name: 'Water', icon: 'water' },
  { id: 'internet@demobank', name: 'Internet', icon: 'wifi' },
]

// A known person or bill, or just the ID for somebody new.
export function whoIs(id) {
  return [...PEOPLE, ...BILLS].find((p) => p.id === id) ?? { id, name: id, tint: 4, unknown: true }
}

export const CITIES = ['Chennai', 'Bengaluru', 'Delhi', 'Dubai']

// The made-up earlier payments were all made from "my-phone" (app/bank.py).
export const DEVICES = [
  { id: 'my-phone', name: 'My usual phone' },
  { id: 'new-phone', name: 'A new phone' },
]

// Same as PIN in app/bank.py. Shown on the bank side only because this is a demo.
export const DEMO_PIN = '4821'

// Links in made-up messages. The app never opens them; the scanner reads them as text.
export const MESSAGES = [
  { id: 1, from: 'Ravi Kumar', text: 'Read this for the exam', link: 'https://en.wikipedia.org/wiki/Bank' },
  { id: 2, from: 'Unknown number', text: 'You have a cashback of ₹2,000 waiting. Claim it today', link: 'http://cashback-offer.example/claim' },
  { id: 3, from: 'Unknown number', text: 'Your account is locked. Verify now', link: 'http://192.0.2.10/demobank-login' },
]

// QR codes to try without a camera. The backend draws them and then really reads them (app/qr.py).
export const SAMPLE_CODES = [
  { name: 'Tea stall, ₹240', text: 'safepay://pay?pa=teastall@demobank&pn=Kumar%20Tea%20Stall&am=240' },
  { name: 'Scam sticker', text: 'http://192.0.2.10/demobank-login' },
]
