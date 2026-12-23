// ALL DATA IN THIS FILE IS FAKE. It only fills in the demo's choices: the risk scores,
// link results and decisions come from the Python backend.

export const KNOWN_RECEIVERS = ['amma@demobank', 'grocer@demobank', 'rent@demobank']

export const CITIES = ['Chennai', 'Bengaluru', 'Delhi', 'Dubai']

// The made-up earlier payments were all made from "my-phone" (app/bank.py).
export const DEVICES = [
  { id: 'my-phone', name: 'My usual phone' },
  { id: 'new-phone', name: 'A new phone' },
]

// Same as PIN in app/bank.py. Shown on screen only because this is a demo.
export const DEMO_PIN = '4821'

// Links in made-up messages. The app never opens them; the scanner reads them as text.
export const MESSAGES = [
  { id: 1, from: 'Friend', text: 'Read this for the exam', link: 'https://en.wikipedia.org/wiki/Bank' },
  { id: 2, from: 'Unknown', text: 'You won a cashback! Claim now', link: 'http://cashback-offer.example/claim' },
  { id: 3, from: 'Unknown', text: 'Your account is locked. Verify', link: 'http://192.0.2.10/demobank-login' },
]
