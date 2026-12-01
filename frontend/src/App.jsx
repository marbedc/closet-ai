import { useEffect, useState } from 'react'
import './App.css'
import { getImageUrl, getWardrobeItems, uploadClothingImage } from './services/api.js'

function App() {
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [items, setItems] = useState([])
  const [form, setForm] = useState({ category: 'Tops', color: '', pattern: 'Solid', occasion: 'Everyday' })
  const [status, setStatus] = useState({ type: '', message: '' })
  const [isUploading, setIsUploading] = useState(false)
  const [isLoadingItems, setIsLoadingItems] = useState(true)

  useEffect(() => {
    if (!previewUrl) return undefined
    return () => URL.revokeObjectURL(previewUrl)
  }, [previewUrl])

  useEffect(() => {
    getWardrobeItems()
      .then((savedItems) => {
        setItems((currentItems) => {
          const currentIds = new Set(currentItems.map((item) => item.id))
          return [
            ...currentItems,
            ...savedItems.filter((item) => !currentIds.has(item.id)),
          ]
        })
      })
      .catch((error) => {
        setStatus({ type: 'error', message: `${error.message} Make sure the FastAPI backend is running.` })
      })
      .finally(() => setIsLoadingItems(false))
  }, [])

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
    setForm({ ...form, [event.target.name]: event.target.value })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (!selectedFile) {
      setStatus({ type: 'error', message: 'Choose a clothing image before uploading.' })
      return
    }
    setIsUploading(true)
    setStatus({ type: '', message: '' })
    try {
      const uploadedItem = await uploadClothingImage(selectedFile, form)
      setItems((currentItems) => [uploadedItem, ...currentItems])
      setStatus({ type: 'success', message: uploadedItem.message })
      setSelectedFile(null)
      setPreviewUrl('')
      event.target.reset()
    } catch (error) {
      setStatus({ type: 'error', message: `${error.message} Make sure the FastAPI backend is running.` })
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="ClosetAI home"><span className="brand-mark">C</span><span>Closet<span className="brand-accent">AI</span></span></a>
        <span className="status-pill"><span className="status-dot" /> Wardrobe assistant</span>
      </header>

      <section className="hero-section">
        <div>
          <p className="eyebrow">YOUR DIGITAL WARDROBE</p>
          <h1>Build a closet that<br /><span>knows your style.</span></h1>
          <p className="hero-copy">Add your clothes and ClosetAI will help you create outfits for every occasion.</p>
        </div>
        <div className="hero-decoration" aria-hidden="true"><span className="hanger">⌁</span><span className="sparkle sparkle-one">✦</span><span className="sparkle sparkle-two">✧</span></div>
      </section>

      <section className="workspace-grid">
        <form className="card upload-card" onSubmit={handleSubmit}>
          <div className="card-heading"><div><p className="eyebrow">STEP 01</p><h2>Add a clothing item</h2></div><span className="card-icon">＋</span></div>
          <label className={`dropzone ${previewUrl ? 'has-preview' : ''}`}>
            {previewUrl ? <img src={previewUrl} alt="Selected clothing preview" /> : <><span className="upload-icon">↑</span><strong>Choose an image</strong><span>click to browse · JPG, PNG, WebP up to 10 MB</span></>}
            <input type="file" accept="image/png,image/jpeg,image/webp" onChange={handleFileChange} />
          </label>
          <div className="form-grid">
            <label>Category<select name="category" value={form.category} onChange={handleChange}><option>Tops</option><option>Bottoms</option><option>Dresses</option><option>Outerwear</option><option>Shoes</option><option>Accessories</option></select></label>
            <label>Main color<input name="color" value={form.color} onChange={handleChange} placeholder="e.g. navy blue" /></label>
            <label>Pattern<select name="pattern" value={form.pattern} onChange={handleChange}><option>Solid</option><option>Striped</option><option>Floral</option><option>Graphic</option><option>Other</option></select></label>
            <label>Best for<select name="occasion" value={form.occasion} onChange={handleChange}><option>Everyday</option><option>Work</option><option>Formal</option><option>Exercise</option><option>Vacation</option></select></label>
          </div>
          {status.message && <p className={`message ${status.type}`}>{status.message}</p>}
          <button className="primary-button" type="submit" disabled={isUploading}>{isUploading ? 'Adding to wardrobe...' : 'Add to my wardrobe'}{!isUploading && <span>→</span>}</button>
        </form>

        <section className="card wardrobe-card">
          <div className="card-heading"><div><p className="eyebrow">YOUR COLLECTION</p><h2>My wardrobe <span className="item-count">{items.length}</span></h2></div><button className="filter-button" type="button">Filter <span>⌄</span></button></div>
          {isLoadingItems ? <div className="empty-state"><p>Loading your wardrobe...</p></div> : items.length === 0 ? <div className="empty-state"><div className="empty-icon">✦</div><h3>Your wardrobe is ready</h3><p>Upload your first item to start building personalized outfits.</p></div> : <div className="item-grid">{items.map((item) => <article className="clothing-item" key={item.id}><div className="item-image"><img src={getImageUrl(item.image_url)} alt={item.filename} /></div><div className="item-info"><strong>{item.filename}</strong><span>{item.category || 'Uncategorized'} · {item.color || 'Unknown'}</span></div></article>)}</div>}
        </section>
      </section>
      <footer><span>ClosetAI · Your personal styling companion</span><span>Powered by your wardrobe</span></footer>
    </main>
  )
}

export default App
