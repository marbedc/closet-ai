import { useState } from 'react'

const FIELD_OPTIONS = {
  category: ['Tops', 'Bottoms', 'Dresses', 'Outerwear', 'Shoes', 'Accessories'],
  pattern: ['Solid', 'Striped', 'Floral', 'Graphic', 'Other'],
  occasion: ['Everyday', 'Work', 'Formal', 'Exercise', 'Vacation'],
}

function optionsWithCurrentValue(options, currentValue) {
  if (!currentValue || options.includes(currentValue)) return options
  return [currentValue, ...options]
}

function WardrobeEditForm({ item, isSaving, onSave, onCancel }) {
  const [labels, setLabels] = useState({
    category: item.category || '',
    color: item.color || '',
    pattern: item.pattern || '',
    occasion: item.occasion || '',
  })

  function handleChange(event) {
    setLabels((currentLabels) => ({
      ...currentLabels,
      [event.target.name]: event.target.value,
    }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const saved = await onSave(item.id, labels)
    if (saved) onCancel()
  }

  return (
    <form className="card wardrobe-edit-form" onSubmit={handleSubmit}>
      <h3>Edit labels</h3>
      <p className="edit-filename">{item.filename}</p>
      <label>
        Category
        <select name="category" value={labels.category} onChange={handleChange}>
          <option value="">Uncategorized</option>
          {optionsWithCurrentValue(FIELD_OPTIONS.category, labels.category).map((value) => (
            <option key={value} value={value}>{value}</option>
          ))}
        </select>
      </label>
      <label>
        Color
        <input name="color" value={labels.color} onChange={handleChange} />
      </label>
      <label>
        Pattern
        <select name="pattern" value={labels.pattern} onChange={handleChange}>
          <option value="">Not specified</option>
          {optionsWithCurrentValue(FIELD_OPTIONS.pattern, labels.pattern).map((value) => (
            <option key={value} value={value}>{value}</option>
          ))}
        </select>
      </label>
      <label>
        Best for
        <select name="occasion" value={labels.occasion} onChange={handleChange}>
          <option value="">Not specified</option>
          {optionsWithCurrentValue(FIELD_OPTIONS.occasion, labels.occasion).map((value) => (
            <option key={value} value={value}>{value}</option>
          ))}
        </select>
      </label>
      <div className="edit-actions">
        <button className="primary-button" type="submit" disabled={isSaving}>
          {isSaving ? 'Saving...' : 'Save labels'}
        </button>
        <button className="filter-button" type="button" onClick={onCancel} disabled={isSaving}>
          Cancel
        </button>
      </div>
    </form>
  )
}

export default WardrobeEditForm
