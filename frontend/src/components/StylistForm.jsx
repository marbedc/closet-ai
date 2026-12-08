import './StylistForm.css'

const occasions = [
  'Casual',
  'Class',
  'Work',
  'Interview',
  'Party',
  'Formal Event',
  'Exercise',
  'Sleep',
]

function StylistForm({
  occasion,
  onOccasionChange,
  preferredColor,
  onPreferredColorChange,
  onGenerate,
  isGenerating,
  isWardrobeEmpty,
}) {
  return (
    <section className="stylist-form">
      <div className="stylist-intro">
        <span className="stylist-sparkle">✦</span>

        <div>
          <h2>Create an outfit with ClosetAI</h2>
          <p>
            Get a personalized outfit recommendation
            from your wardrobe.
          </p>
        </div>
      </div>

      <div className="stylist-fields">
        <label>
          What's the occasion?
          <select
            value={occasion}
            onChange={(event) =>
              onOccasionChange(event.target.value)
            }
            disabled={isGenerating}
          >
            <option value="">Choose an occasion</option>

            {occasions.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>

        <label>
          Preferred color (optional)
          <input
            type="text"
            placeholder="e.g. beige, blue"
            value={preferredColor}
            onChange={(event) =>
              onPreferredColorChange(event.target.value)
            }
            disabled={isGenerating}
          />
        </label>

        <button
          type="button"
          className="stylist-generate-button"
          onClick={onGenerate}
          disabled={
            !occasion ||
            isGenerating ||
            isWardrobeEmpty
          }
        >
          {isGenerating
            ? 'Generating...'
            : '✦ Generate outfit'}
        </button>
      </div>
    </section>
  )
}

export default StylistForm