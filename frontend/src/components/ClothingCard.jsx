import { getImageUrl } from '../services/api.js'

function ClothingCard({ item, onEdit, onDelete, isDeleting }) {
  return (
    <article className="clothing-item">
      <div className="item-image">
        <img src={getImageUrl(item.image_url)} alt={item.filename} />
      </div>
      <div className="item-info">
        <strong>{item.filename}</strong>
        <span>{item.category || 'Uncategorized'} · {item.color || 'Unknown'}</span>
        <span>Pattern: {item.pattern || 'Not specified'}</span>
        <span>Best for: {item.occasion || 'Not specified'}</span>
      </div>
      <div className="item-actions">
        <button className="filter-button" type="button" onClick={onEdit}>
          Edit labels
        </button>
        <button className="delete-button" type="button" onClick={onDelete} disabled={isDeleting}>
          {isDeleting ? 'Deleting...' : 'Delete'}
        </button>
      </div>
    </article>
  )
}

export default ClothingCard