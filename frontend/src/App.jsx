import { useEffect, useState } from 'react'
import './App.css'
import UploadForm from './components/UploadForm.jsx'
import WardrobeGallery from './components/WardrobeGallery.jsx'
import {
  deleteClothingItem,
  getWardrobeItems,
  updateClothingItem,
} from './services/api.js'

function App() {
  const [items, setItems] = useState([])
  const [loadError, setLoadError] = useState('')
  const [isLoadingItems, setIsLoadingItems] = useState(true)
  const [actionNotice, setActionNotice] = useState({ type: '', message: '' })
  const [savingItemId, setSavingItemId] = useState(null)
  const [deletingItemId, setDeletingItemId] = useState(null)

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
        setLoadError(`${error.message} Make sure the FastAPI backend is running.`)
      })
      .finally(() => setIsLoadingItems(false))
  }, [])

  function handleItemAdded(item) {
    setItems((currentItems) => [item, ...currentItems])
  }

  async function handleItemUpdate(itemId, labels) {
    setActionNotice({ type: '', message: '' })
    setSavingItemId(itemId)
    try {
      const updatedItem = await updateClothingItem(itemId, labels)
      setItems((currentItems) => currentItems.map(
        (item) => item.id === itemId ? updatedItem : item,
      ))
      setActionNotice({ type: 'success', message: 'Item labels saved.' })
      return true
    } catch (error) {
      setActionNotice({ type: 'error', message: error.message })
      return false
    } finally {
      setSavingItemId(null)
    }
  }

  async function handleItemDelete(itemId) {
    setActionNotice({ type: '', message: '' })
    setDeletingItemId(itemId)
    try {
      await deleteClothingItem(itemId)
      setItems((currentItems) => currentItems.filter((item) => item.id !== itemId))
      setActionNotice({ type: 'success', message: 'Item deleted from your wardrobe.' })
      return true
    } catch (error) {
      setActionNotice({ type: 'error', message: error.message })
      try {
        setItems(await getWardrobeItems())
      } catch (refreshError) {
        setActionNotice({
          type: 'error',
          message: `${error.message} Could not refresh the wardrobe: ${refreshError.message}`,
        })
      }
      return false
    } finally {
      setDeletingItemId(null)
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

      {actionNotice.message && (
        <p
          className={`message ${actionNotice.type}`}
          role={actionNotice.type === 'error' ? 'alert' : 'status'}
        >
          {actionNotice.message}
        </p>
      )}
      <section className="workspace-grid">
        <UploadForm onItemAdded={handleItemAdded} />
        <WardrobeGallery
          items={items}
          isLoading={isLoadingItems}
          loadError={loadError}
          onUpdateItem={handleItemUpdate}
          onDeleteItem={handleItemDelete}
          savingItemId={savingItemId}
          deletingItemId={deletingItemId}
        />
      </section>
      <footer><span>ClosetAI · Your personal styling companion</span><span>Powered by your wardrobe</span></footer>
    </main>
  )
}

export default App
