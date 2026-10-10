export function Broken({ items, onPick }) {
  return (
    <div className="app select-none" style={{ height: '42px' }}>
      <h1>Title</h1>
      <h3>Subtitle set with a heading level</h3>
      <div onClick={onPick} style={{ background: '#3b82f6', padding: '15px' }}>
        Pick one
      </div>
      <a href="#" onClick={onPick}>click here</a>
      <img src="/logo.png" />
      <input placeholder="Email address" />
      <button style={{ outline: 'none', zIndex: 9999 }} tabIndex="3">
        <svg width="12" height="12" />
      </button>
      <button>Submit</button>
      <span className="truncate">{items[0] && items[0].veryLongName}</span>
      <p style={{ fontSize: '10px', transition: 'width 500ms', animation: 'spin 2s infinite' }}>
        Lorem ipsum dolor sit amet
      </p>
      {items.length > 0 && <ul>{items.map((i) => <div key={i.id}>{i.name}</div>)}</ul>}
      <span>Something went wrong</span>
    </div>
  )
}
