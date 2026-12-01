import { useEffect, useState } from 'react'
import { uploadClothingImage } from '../services/api.js'

const INITIAL_FORM = {
  category: 'Tops',
  color: '',
  pattern: 'Solid',
  occasion: 'Everyday',
}

function UploadForm({ onItemAdded }) {
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [form, setForm] = useState(INITIAL_FORM)
  const [status, setStatus] = useState({ type: '', message: '' })
  const [isUploading, setIsUploading] = useState(false)

  useEffect(() => {
    if (!previewUrl) return undefined
    return () => URL.revokeObjectURL(previewUrl)
  }, [previewUrl])

  function handleFileChange(event) {
    const file = event.target.files?.[0]
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setStatus({ type: 'error', message: 'Please choose a JPG, PNG, or WebP image.' })
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setStatus({ type: 'error', message: 'Choose an image up to 10 MB.' })
      return
    }
    setSelectedFile(file)
    setPreviewUrl(URL.createObjectURL(file))
    setStatus({ type: '', message: '' })
  }

  function handleChange(event) {
    setForm((currentForm) => ({
      ...currentForm,
      [event.target.name]: event.target.value,
    }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (!selectedFile) {
      setStatus({ type: 'error', message: 'Choose a clothing image before uploading.' })
      return
    }

    const formElement = event.currentTarget
    setIsUploading(true)
    setStatus({ type: '', message: '' })
    try {
      const uploadedItem = await uploadClothingImage(selectedFile, form)
      onItemAdded(uploadedItem)
      setStatus({ type: 'success', message: uploadedItem.message })
      setSelectedFile(null)
      setPreviewUrl('')
      formElement.reset()
    } catch (error) {
      setStatus({
        type: 'error',
        message: `${error.message} Make sure the FastAPI backend is running.`,
      })
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <form className="card upload-card" onSubmit={handleSubmit}>
      <div className="card-heading">
        <div><p className="eyebrow">STEP 01</p><h2>Add a clothing item</h2></div>
        <span className="card-icon">＋</span>
      </div>
      <label className={`dropzone ${previewUrl ? 'has-preview' : ''}`}>
        {previewUrl
          ? <img src={previewUrl} alt="Selected clothing preview" />
          : <>
              <span className="upload-icon">↑</span>
              <strong>Choose an image</strong>
              <span>click to browse · JPG, PNG, WebP up to 10 MB</span>
            </>}
        <input
          type="file"
          accept="image/png,image/jpeg,image/webp"
          onChange={handleFileChange}
        />
      </label>
      <div className="form-grid">
        <label>
          Category
          <select name="category" value={form.category} onChange={handleChange}>
            <option>Tops</option><option>Bottoms</option><option>Dresses</option>
            <option>Outerwear</option><option>Shoes</option><option>Accessories</option>
          </select>
        </label>
        <label>
          Main color
          <input
            name="color"
            value={form.color}
            onChange={handleChange}
            placeholder="e.g. navy blue"
          />
        </label>
        <label>
          Pattern
          <select name="pattern" value={form.pattern} onChange={handleChange}>
            <option>Solid</option><option>Striped</option><option>Floral</option>
            <option>Graphic</option><option>Other</option>
          </select>
        </label>
        <label>
          Best for
          <select name="occasion" value={form.occasion} onChange={handleChange}>
            <option>Everyday</option><option>Work</option><option>Formal</option>
            <option>Exercise</option><option>Vacation</option>
          </select>
        </label>
      </div>
      {status.message && <p className={`message ${status.type}`}>{status.message}</p>}
      <button className="primary-button" type="submit" disabled={isUploading}>
        {isUploading ? 'Adding to wardrobe...' : 'Add to my wardrobe'}
        {!isUploading && <span>→</span>}
      </button>
    </form>
  )
}

export default UploadForm