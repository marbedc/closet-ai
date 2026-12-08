import { useEffect, useState } from 'react'
import './App.css'
import UploadForm from './components/UploadForm.jsx'
import WardrobeGallery from './components/WardrobeGallery.jsx'
import StylistForm from './components/StylistForm.jsx'
import OutfitCard from './components/OutfitCard.jsx'
import {
  deleteClothingItem,
  getWardrobeItems,
  updateClothingItem,
  getOutfitRecommendation,
} from './services/api.js'


function App() {
  const [items, setItems] = useState([])
  const [loadError, setLoadError] = useState('')
  const [isLoadingItems, setIsLoadingItems] = useState(true)
  const [actionNotice, setActionNotice] = useState({ type: '', message: '' })
  const [savingItemId, setSavingItemId] = useState(null)
  const [deletingItemId, setDeletingItemId] = useState(null)
  const [generatedOccasion, setGeneratedOccasion] = useState('')
  // Stylist state
const [occasion, setOccasion] = useState('')
const [preferredColor, setPreferredColor] = useState('')
const [isGeneratingOutfit, setIsGeneratingOutfit] = useState(false)
const [recommendation, setRecommendation] = useState(null)
const [stylistError, setStylistError] = useState('')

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

  async function handleGenerateOutfit() {
    if (!occasion || items.length === 0 || isGeneratingOutfit) {
      return
    }
  
    setStylistError('')
    setRecommendation(null)
    setIsGeneratingOutfit(true)
  
    try {
      const preferredColors = preferredColor
        .split(',')
        .map((color) => color.trim().toLowerCase())
        .filter(Boolean)
  
      const result = await getOutfitRecommendation(
        occasion,
        preferredColors
      )
  
      setRecommendation(result)
      setGeneratedOccasion(occasion)
  
      //console.log('Stylist recommendation:', result)
  
    } catch (error) {
      setStylistError(error.message)
    } finally {
      setIsGeneratingOutfit(false)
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
      <StylistForm
        occasion={occasion}
        onOccasionChange={setOccasion}
        preferredColor={preferredColor}
        onPreferredColorChange={setPreferredColor}
        onGenerate={handleGenerateOutfit}
        isGenerating={isGeneratingOutfit}
        isWardrobeEmpty={isLoadingItems || items.length === 0}
      />

      {stylistError && (
        <p className="message error" role="alert">
          {stylistError}
        </p>
      )}

      {recommendation?.needs_clarification && (
        <p className="message" role="status">
          {recommendation.clarification_question}
        </p>
      )}

      {actionNotice.message && (
        <p
          className={`message ${actionNotice.type}`}
          role={actionNotice.type === 'error' ? 'alert' : 'status'}
        >
          {actionNotice.message}
        </p>
      )}
      <section className="workspace-grid">

{/* Left column: Upload and wardrobe */}
<div className="wardrobe-column">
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
</div>

{/* Right column: AI recommendation */}
<div className="recommendation-column">

  {isGeneratingOutfit ? (
    <section className="card recommendation-placeholder">
      <div className="stylist-spinner" />
      <h2>Creating your outfit...</h2>
      <p>
        ClosetAI is finding the best combination
        from your wardrobe.
      </p>
    </section>

  ) : recommendation?.outfits?.length > 0 ? (
    recommendation.outfits.map((outfit, index) => (
      <OutfitCard
        key={index}
        outfit={outfit}
        wardrobeItems={items}
        occasion={generatedOccasion}
        onTryAnother={handleGenerateOutfit}
        isGenerating={isGeneratingOutfit}
      />
    ))

  ) : (
    <section className="card recommendation-placeholder">
      <p className="eyebrow">
        ✦ YOUR AI RECOMMENDATION
      </p>

      <div className="recommendation-empty">
        <span className="recommendation-icon">✦</span>

        <h2>
          {stylistError
            ? 'Something went wrong'
            : recommendation?.needs_clarification
              ? 'Let’s complete your wardrobe'
              : 'Your next outfit awaits'}
        </h2>

        <p>
          {stylistError ||
            recommendation?.clarification_question ||
            'Choose an occasion and generate a personalized outfit from your wardrobe.'}
        </p>
      </div>
    </section>
  )}

</div>
</section>
      <footer><span>ClosetAI · Your personal styling companion</span><span>Powered by your wardrobe</span></footer>
    </main>
  )
}

export default App
