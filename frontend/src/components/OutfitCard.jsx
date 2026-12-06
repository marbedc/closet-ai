import { getImageUrl } from '../services/api.js'
import './OutfitCard.css'

function OutfitCard({
  outfit,
  wardrobeItems,
  occasion,
  onTryAnother,
  isGenerating,
}) {
  const matchedItems = (outfit?.items || [])
    .map((recommendedItem) => {
      const clothingItem = wardrobeItems.find(
        (item) => item.id === recommendedItem.item_id
      )

      if (!clothingItem) return null

      return {
        ...clothingItem,
        role: recommendedItem.role,
      }
    })
    .filter(Boolean)

  return (
    <section className="card outfit-card">
      <p className="eyebrow">✦ YOUR AI RECOMMENDATION</p>

      <h2>Your {occasion.toLowerCase()} outfit</h2>

      <p className="outfit-explanation">
        {outfit.explanation}
      </p>

      <div className="outfit-items">
        {matchedItems.map((item) => (
          <article className="outfit-item" key={item.id}>
            <div className="outfit-item-image">
              <span className="outfit-role">
                {item.role}
              </span>

              <img
                src={getImageUrl(item.image_url)}
                alt={`${item.color} ${item.category}`}
              />
            </div>

            <div className="outfit-item-info">
              <strong>{item.color} {item.category}</strong>
              <span>Pattern: {item.pattern}</span>
              <span>Best for: {item.occasion}</span>
            </div>
          </article>
        ))}
      </div>

      {matchedItems.length < (outfit?.items?.length || 0) && (
        <p className="message error">
          Some recommended items are no longer available.
        </p>
      )}

      <div className="outfit-actions">
        <button
          type="button"
          className="outfit-save-button"
          disabled
        >
          ♡ Save outfit
        </button>

        <button
          type="button"
          className="outfit-retry-button"
          onClick={onTryAnother}
          disabled={isGenerating}
        >
          ↻ Try another
        </button>
      </div>
    </section>
  )
}

export default OutfitCard