import { useState } from 'react'
import ClothingCard from './ClothingCard.jsx'
import WardrobeEditForm from './WardrobeEditForm.jsx'
import './WardrobeGallery.css'

const ALL_CATEGORIES = '__all__'

function WardrobeGallery({
  items,
  isLoading,
  loadError,
  onUpdateItem,
  onDeleteItem,
  savingItemId,
  deletingItemId,
}) {
  const [isFilterOpen, setIsFilterOpen] = useState(false)
  const [selectedCategory, setSelectedCategory] = useState(ALL_CATEGORIES)
  const [editingItemId, setEditingItemId] = useState(null)
  const [confirmingItemId, setConfirmingItemId] = useState(null)

  const categories = [...new Set(
    items.map((item) => item.category || 'Uncategorized'),
  )].sort((first, second) => first.localeCompare(second))
  const filteredItems = selectedCategory === ALL_CATEGORIES
    ? items
    : items.filter((item) => (item.category || 'Uncategorized') === selectedCategory)

  async function handleDelete(itemId) {
    const deleted = await onDeleteItem(itemId)
    if (deleted) setConfirmingItemId(null)
  }

  return (
    <section className="card wardrobe-card">
      <div className="card-heading">
        <div>
          <p className="eyebrow">YOUR COLLECTION</p>
          <h2>My wardrobe <span className="item-count">{items.length}</span></h2>
        </div>
        <button
          className="filter-button"
          type="button"
          aria-expanded={isFilterOpen}
          aria-controls="wardrobe-filter"
          onClick={() => setIsFilterOpen((isOpen) => !isOpen)}
        >
          Filter <span>⌄</span>
        </button>
      </div>
      {isFilterOpen && (
        <div className="filter-options" id="wardrobe-filter">
          <label htmlFor="wardrobe-category-filter">Category</label>
          <select
            id="wardrobe-category-filter"
            value={selectedCategory}
            onChange={(event) => setSelectedCategory(event.target.value)}
          >
            <option value={ALL_CATEGORIES}>All categories</option>
            {categories.map((category) => (
              <option key={category} value={category}>{category}</option>
            ))}
          </select>
        </div>
      )}
      {isLoading
        ? <div className="empty-state"><p>Loading your wardrobe...</p></div>
        : items.length === 0
          ? loadError
            ? <div className="empty-state"><p className="message error">{loadError}</p></div>
            : <div className="empty-state">
                <div className="empty-icon">✦</div>
                <h3>Your wardrobe is ready</h3>
                <p>Upload your first item to start building personalized outfits.</p>
              </div>
          : <>
              {loadError && <p className="message error">{loadError}</p>}
              {filteredItems.length === 0
                ? <div className="empty-state">
                  <p>No items in this category.</p>
                  <button
                    className="filter-button"
                    type="button"
                    onClick={() => setSelectedCategory(ALL_CATEGORIES)}
                  >
                    Show all items
                  </button>
                </div>
                : <div className="item-grid">
                  {filteredItems.map((item) => {
                    const isEditing = editingItemId === item.id
                    const isConfirmingDelete = confirmingItemId === item.id
                    return (
                      <div className="wardrobe-item-entry" key={item.id}>
                        {isEditing
                          ? <WardrobeEditForm
                              item={item}
                              isSaving={savingItemId === item.id}
                              onSave={onUpdateItem}
                              onCancel={() => setEditingItemId(null)}
                            />
                          : <ClothingCard
                              item={item}
                              onEdit={() => {
                                setConfirmingItemId(null)
                                setEditingItemId(item.id)
                              }}
                              onDelete={() => {
                                setEditingItemId(null)
                                setConfirmingItemId(item.id)
                              }}
                              isDeleting={deletingItemId === item.id}
                            />}
                        {isConfirmingDelete && (
                          <div
                            className="delete-confirmation"
                            role="group"
                            aria-label={`Confirm deleting ${item.filename}`}
                          >
                            <p>
                              Delete {item.filename}? This also removes its image
                              and any saved outfit or recommendation links.
                            </p>
                            <div className="edit-actions">
                              <button
                                className="delete-button"
                                type="button"
                                onClick={() => handleDelete(item.id)}
                                disabled={deletingItemId === item.id}
                              >
                                {deletingItemId === item.id ? 'Deleting...' : 'Delete item'}
                              </button>
                              <button
                                className="filter-button"
                                type="button"
                                onClick={() => setConfirmingItemId(null)}
                                disabled={deletingItemId === item.id}
                              >
                                Cancel
                              </button>
                            </div>
                          </div>
                        )}
                      </div>
                    )
                  })}
                </div>}
            </>}
    </section>
  )
}

export default WardrobeGallery