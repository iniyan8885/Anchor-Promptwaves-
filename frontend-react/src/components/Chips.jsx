export default function Chips({ items, activeIndex = -1, onSelect, id }) {
  return (
    <div className="chips" id={id}>
      {items.map((item, idx) => {
        const label = typeof item === 'string' ? item : item.label;
        const isActive = idx === activeIndex;
        return (
          <button
            key={label}
            type="button"
            className={`chip${isActive ? ' on' : ''}`}
            onClick={() => onSelect(item, idx)}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
}
