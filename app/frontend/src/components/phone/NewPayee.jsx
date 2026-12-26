// Pay somebody by typing their SafePay ID, or pick a contact.
import { useState } from 'react'
import { PEOPLE } from '../../dummyData'
import Avatar from './Avatar'
import TopBar from './TopBar'

export default function NewPayee({ onBack, onOpen }) {
  const [text, setText] = useState('')
  const id = text.trim().toLowerCase()
  const found = PEOPLE.filter((p) => `${p.name} ${p.id}`.toLowerCase().includes(id))
  const isId = /^[a-z0-9._-]+@[a-z0-9]+$/.test(id)

  return (
    <div className="screen">
      <TopBar title="Pay by ID" onBack={onBack} />
      <form
        onSubmit={(event) => {
          event.preventDefault()
          if (isId) onOpen(id)
        }}
      >
        <label>
          Name or SafePay ID
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="name@demobank"
            autoComplete="off"
            maxLength={100}
            autoFocus
          />
        </label>
        {isId && !PEOPLE.some((p) => p.id === id) && <button className="wide">Continue to {id}</button>}
      </form>
      {found.map((person) => (
        <button key={person.id} className="payment-row" onClick={() => onOpen(person.id)}>
          <Avatar person={person} />
          <span className="grow">
            <span className="name">{person.name}</span>
            <span className="muted">{person.id}</span>
          </span>
        </button>
      ))}
    </div>
  )
}
