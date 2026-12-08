import { useEffect, useState } from 'react'
import {
  analyzeClothingImage,
  confirmClothingImage,
  discardClothingAnalysis,
  uploadClothingImage,
} from '../services/api.js'
import './UploadForm.css'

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
  const [analysisId, setAnalysisId] = useState('')
  const [canUploadManually, setCanUploadManually] = useState(false)
  const [busyAction, setBusyAction] = useState('')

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
    if (analysisId) {
      discardClothingAnalysis(analysisId).catch((error) => {
        setStatus({ type: 'error', message: error.message })
      })
    }
    setAnalysisId('')
    setCanUploadManually(false)
    setForm(INITIAL_FORM)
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

  function handleManualMode() {
    setCanUploadManually(true)
    setStatus({
      type: 'success',
      message: 'Enter the labels yourself, then save without sending the image to Gemini.',
    })
  }

  function resetAfterSave(formElement, item) {
    onItemAdded(item)
    setStatus({ type: 'success', message: item.message })
    setSelectedFile(null)
    setPreviewUrl('')
    setAnalysisId('')
    setCanUploadManually(false)
    setForm(INITIAL_FORM)
    formElement.reset()
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (!selectedFile) {
      setStatus({ type: 'error', message: 'Choose a clothing image before analyzing it.' })
      return
    }

    const formElement = event.currentTarget
    if (!analysisId) {
      setBusyAction('analyzing')
      setStatus({ type: '', message: '' })
      try {
        const analysis = await analyzeClothingImage(selectedFile)
        setAnalysisId(analysis.analysis_id)
        setForm({
          category: analysis.suggested_labels.category ?? '',
          color: analysis.suggested_labels.color ?? '',
          pattern: analysis.suggested_labels.pattern ?? '',
          occasion: analysis.suggested_labels.occasion ?? '',
        })
        setCanUploadManually(false)
        setStatus({
          type: 'success',
          message: 'Gemini suggested these labels. Review and edit them before saving.',
        })
      } catch (error) {
        setCanUploadManually(true)
        setStatus({
          type: 'error',
          message: `${error.message} You can continue with manual labels.`,
        })
      } finally {
        setBusyAction('')
      }
      return
    }

    setBusyAction('saving')
    setStatus({ type: '', message: '' })
    try {
      const savedItem = await confirmClothingImage(analysisId, form)
      resetAfterSave(formElement, savedItem)
    } catch (error) {
      setAnalysisId('')
      setCanUploadManually(true)
      setStatus({
        type: 'error',
        message: `${error.message} Analyze the image again or continue manually.`,
      })
    } finally {
      setBusyAction('')
    }
  }

  async function handleManualUpload(event) {
    event.preventDefault()
    if (!selectedFile) return

    const formElement = event.currentTarget.form
    setBusyAction('saving')
    setStatus({ type: '', message: '' })
    try {
      const savedItem = await uploadClothingImage(selectedFile, form)
      resetAfterSave(formElement, savedItem)
    } catch (error) {
      setStatus({
        type: 'error',
        message: `${error.message} Make sure the FastAPI backend is running.`,
      })
    } finally {
      setBusyAction('')
    }
  }

  async function handleDiscardAnalysis() {
    setBusyAction('discarding')
    try {
      await discardClothingAnalysis(analysisId)
      setAnalysisId('')
      setCanUploadManually(true)
      setStatus({
        type: 'success',
        message: 'Suggestions discarded. Edit the labels or analyze the image again.',
      })
    } catch (error) {
      setAnalysisId('')
      setCanUploadManually(true)
      setStatus({ type: 'error', message: error.message })
    } finally {
      setBusyAction('')
    }
  }

  const canEditLabels = Boolean(analysisId) || canUploadManually

  return (
    <form className="card upload-card" onSubmit={handleSubmit}>
      <div className="card-heading">
        <div>
          <p className="eyebrow">{analysisId ? 'STEP 02 · REVIEW' : 'STEP 01'}</p>
          <h2>{analysisId ? 'Review suggested labels' : 'Add a clothing item'}</h2>
        </div>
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
          <select
            name="category"
            value={form.category}
            onChange={handleChange}
            disabled={!canEditLabels || Boolean(busyAction)}
          >
            <option value="">Not specified</option>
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
            disabled={!canEditLabels || Boolean(busyAction)}
          />
        </label>
        <label>
          Pattern
          <select
            name="pattern"
            value={form.pattern}
            onChange={handleChange}
            disabled={!canEditLabels || Boolean(busyAction)}
          >
            <option value="">Not specified</option>
            <option>Solid</option><option>Striped</option><option>Floral</option>
            <option>Graphic</option><option>Other</option>
          </select>
        </label>
        <label>
          Best for
          <select
            name="occasion"
            value={form.occasion}
            onChange={handleChange}
            disabled={!canEditLabels || Boolean(busyAction)}
          >
            <option value="">Not specified</option>
            <option>Everyday</option><option>Work</option><option>Formal</option>
            <option>Exercise</option><option>Vacation</option>
          </select>
        </label>
      </div>
      {status.message && <p className={`message ${status.type}`}>{status.message}</p>}
      <button className="primary-button" type="submit" disabled={Boolean(busyAction)}>
        {busyAction === 'analyzing'
          ? 'Analyzing image...'
          : busyAction === 'saving'
            ? 'Saving to wardrobe...'
            : analysisId
              ? 'Confirm and save'
              : canUploadManually
                ? 'Analyze with Gemini'
                : 'Analyze image'}
        {!busyAction && <span>→</span>}
      </button>
      {analysisId && (
        <button
          className="secondary-button"
          type="button"
          onClick={handleDiscardAnalysis}
          disabled={Boolean(busyAction)}
        >
          Discard suggestions
        </button>
      )}
      {selectedFile && !analysisId && !canUploadManually && (
        <button
          className="secondary-button"
          type="button"
          onClick={handleManualMode}
          disabled={Boolean(busyAction)}
        >
          Enter labels manually
        </button>
      )}
      {canUploadManually && (
        <button
          className="secondary-button"
          type="button"
          onClick={handleManualUpload}
          disabled={Boolean(busyAction)}
        >
          {busyAction === 'saving' ? 'Saving manually...' : 'Save with manual labels'}
        </button>
      )}
    </form>
  )
}

export default UploadForm