<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'

const route = useRoute()
const router = useRouter()
const image = ref(null)
const relatedImages = ref([])
const showLicenseModal = ref(false)
const backgroundColor = ref('transparent')

// Preset colors for quick selection
const presetColors = [
  'transparent',
  '#ffffff',
  '#000000',
  '#f8fafc',
  '#1e293b',
  '#ef4444',
  '#f97316',
  '#f59e0b',
  '#84cc16',
  '#10b981',
  '#06b6d4',
  '#3b82f6',
  '#6366f1',
  '#8b5cf6',
  '#d946ef',
  '#f43f5e'
]

onMounted(async () => {
  try {
    const imageId = route.params.id
    const response = await axios.get(`/api/image/${imageId}`)
    image.value = response.data
    
    // Fetch related images based on tags
    if (response.data.tags && response.data.tags.length > 0) {
      const firstTag = response.data.tags[0].name
      const relatedRes = await axios.get(`/api/images?tag=${firstTag}`)
      relatedImages.value = relatedRes.data
        .filter(img => img.id !== parseInt(imageId))
        .slice(0, 4)
    }
  } catch (error) {
    console.error('Error fetching image details:', error)
  }
})

function downloadSVG() {
  if (!image.value) return
  // Open modal instead of immediate download
  showLicenseModal.value = true
}

async function confirmDownload() {
  showLicenseModal.value = false
  
  if (backgroundColor.value === 'transparent') {
    // If transparent, use the direct download link
    window.location.href = `/api/download/${image.value.id}`
  } else {
    // If background color is selected, fetch SVG, modify it, and download client-side
    try {
      const response = await axios.get(image.value.url, { responseType: 'text' })
      let svgContent = response.data
      
      // Basic SVG parsing to insert background rect
      // Find the opening <svg> tag
      const svgTagMatch = svgContent.match(/<svg[^>]*>/)
      if (svgTagMatch) {
        const svgTag = svgTagMatch[0]
        const restOfSvg = svgContent.slice(svgTagMatch.index + svgTag.length)
        
        // Create background rect
        // We need to try to get width/height from viewBox or attributes to ensure rect covers everything
        // For simplicity, we'll use 100% width/height which usually works for inline SVGs or those with viewbox
        const bgRect = `<rect width="100%" height="100%" fill="${backgroundColor.value}" />`
        
        // Construct new SVG
        const newSvgContent = `${svgTag}\n${bgRect}\n${restOfSvg}`
        
        // Create blob and download
        const blob = new Blob([newSvgContent], { type: 'image/svg+xml' })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = 'logo.svg'
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
      } else {
        // Fallback if regex fails (unlikely for valid SVG)
        window.location.href = `/api/download/${image.value.id}`
      }
    } catch (error) {
      console.error('Error preparing download:', error)
      // Fallback to original download
      window.location.href = `/api/download/${image.value.id}`
    }
  }
}

function navigateWithTag(tagName) {
  // Navigate to homepage with tag filter
  router.push({ name: 'home', query: { tag: tagName } })
}
</script>

<template>
  <div v-if="image" class="detail-container">
    <div class="detail-content">
      <!-- Image Display -->
      <div class="image-section">
        <div class="image-display" :style="{ backgroundColor: backgroundColor }">
          <img :src="image.url" :alt="image.filename" />
        </div>
      </div>

      <!-- Info Section -->
      <div class="info-section">
        <!-- Color Controls -->
        <div class="color-controls">
          <label class="color-label">Background Color</label>
          <div class="color-presets">
            <button 
              v-for="color in presetColors" 
              :key="color"
              class="color-preset-btn"
              :class="{ active: backgroundColor === color, 'is-transparent': color === 'transparent' }"
              :style="{ backgroundColor: color !== 'transparent' ? color : '' }"
              @click="backgroundColor = color"
              :title="color"
            >
              <span v-if="color === 'transparent'" class="transparent-icon">/</span>
            </button>
            <div class="custom-color-wrapper">
              <input 
                type="color" 
                v-model="backgroundColor" 
                class="custom-color-input"
                title="Custom Color"
              />

              <div class="custom-color-icon" :style="{ backgroundColor: backgroundColor }"></div>
            </div>
          </div>
        </div>

        <button @click="downloadSVG" class="download-button">

          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
            <polyline points="7 10 12 15 17 10"></polyline>
            <line x1="12" y1="15" x2="12" y2="3"></line>
          </svg>
          Download SVG
        </button>

        <!-- License Modal -->
        <div v-if="showLicenseModal" class="modal-backdrop" @click.self="showLicenseModal = false">
          <div class="modal-content">
            <h2>Image License</h2>
            <div class="license-content">
              <p>This license applies to all images provided on this website.</p>

              <h4>Permissions</h4>
              <ul>
                <li>You may <strong>download</strong>, <strong>modify</strong>, and <strong>use</strong> the images for personal or commercial purposes, including for branding, marketing, and advertising.</li>
                <li>You may incorporate the images into your own designs, products, or services.</li>
              </ul>

              <h4>Restrictions</h4>
              <ul>
                <li>You <strong>may not</strong> sell, redistribute, or otherwise offer the images <strong>as standalone files</strong> or as part of a collection where the primary value is the image itself.</li>
                <li>You may not claim ownership of the original image.</li>
              </ul>

              <h4>Attribution</h4>
              <ul>
                <li>Attribution is <strong>not required</strong>, but appreciated. If you choose to attribute, you may do so in any reasonable manner.</li>
              </ul>

              <h4>Disclaimer</h4>
              <ul>
                <li>The images are provided "as is" without any warranties. The provider is not liable for any damages arising from the use of the images.</li>
              </ul>

              <hr />
              <p>By using the images, you agree to these terms.</p>
            </div>
            <div class="modal-actions">
              <button @click="confirmDownload" class="confirm-btn">I Agree &amp; Download</button>
              <button @click="showLicenseModal = false" class="cancel-btn">Cancel</button>
            </div>
          </div>
        </div>

        <div class="tags-section" v-if="image.tags && image.tags.length > 0">
          <h3>Tags</h3>
          <div class="tags">
            <button 
              v-for="tag in image.tags" 
              :key="tag.name"
              @click="navigateWithTag(tag.name)"
              class="tag"
            >
              {{ tag.name }}
            </button>
          </div>
        </div>


      </div>
    </div>

    <!-- Related Images -->
    <div class="related-section" v-if="relatedImages.length > 0">
      <h2>Related Logos</h2>
      <div class="related-grid">
        <div v-for="related in relatedImages" :key="related.id" class="related-card">
          <router-link :to="{ name: 'detail', params: { id: related.id } }">
            <img :src="related.url" :alt="related.filename" />
          </router-link>
        </div>
      </div>
    </div>
  </div>
  <div v-else class="loading">
    <div class="spinner"></div>
    <p>Loading...</p>
  </div>
</template>

<style scoped>
.detail-container {
  max-width: 1280px;
  margin: 0 auto;
  padding: 0.5rem 2rem;
}

.detail-content {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 3rem;
  margin-bottom: 4rem;
  align-items: center;
}

.image-section {
  position: sticky;
  top: 100px;
  height: fit-content;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.image-display {
  background: var(--card-bg-alt);
  backdrop-filter: blur(12px);
  border: 2px solid var(--border-color);
  border-radius: 16px;
  padding: 3rem;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.3s ease;
  max-width: 80%;
  margin: 0 auto;
}

.image-display img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.color-controls {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 1.5rem;
}

.color-label {
  display: block;
  font-size: 0.85rem;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 1rem;
  font-weight: 600;
}

.color-presets {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.color-preset-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 2px solid transparent;
  cursor: pointer;
  transition: all 0.2s ease;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  outline: 1px solid rgba(0, 0, 0, 0.3);
}

.color-preset-btn:hover {
  transform: scale(1.1);
}

.color-preset-btn.active {
  border-color: var(--primary-color);
  transform: scale(1.1);
  box-shadow: 0 0 0 2px var(--card-bg), 0 0 0 4px var(--primary-color);
}

.color-preset-btn.is-transparent {
  background: 
    linear-gradient(45deg, #ccc 25%, transparent 25%), 
    linear-gradient(-45deg, #ccc 25%, transparent 25%), 
    linear-gradient(45deg, transparent 75%, #ccc 75%), 
    linear-gradient(-45deg, transparent 75%, #ccc 75%);
  background-size: 8px 8px;
  background-position: 0 0, 0 4px, 4px -4px, -4px 0px;
  background-color: white;
  border: 1px solid var(--border-color);
}

.transparent-icon {
  color: #ef4444;
  font-weight: bold;
  font-size: 1.2rem;
  line-height: 1;
}

.custom-color-wrapper {
  position: relative;
  width: 32px;
  height: 32px;
}

.custom-color-input {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
  z-index: 2;
}

.custom-color-icon {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  background: conic-gradient(red, yellow, lime, aqua, blue, magenta, red);
  outline: 1px solid rgba(0, 0, 0, 0.3);
}

.info-section {
  display: flex;
  flex-direction: column;
  justify-content: space-around;
  height: 100%;
}

.download-button {

  width: 100%;
  padding: 1rem 2rem;
  background: linear-gradient(135deg, #38bdf8, #818cf8);
  border: none;
  border-radius: 12px;
  color: white;
  font-weight: 600;
  font-size: 1rem;
  cursor: pointer;
  transition: transform 0.2s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  position: relative;
}


.download-button:hover {
  transform: translateY(-2px);
}


.license-info {
  margin-top: 2rem;
}

.tags-section h3, .license-info h3 {
  font-size: 1rem;
  font-weight: 600;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin: 0 0 1rem 0;
}

.tags {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.tag {
  background: rgba(56, 189, 248, 0.1);
  color: #38bdf8;
  border: 1px solid rgba(56, 189, 248, 0.2);
  padding: 0.5rem 1rem;
  border-radius: 9999px;
  font-size: 0.85rem;
  font-weight: 500;
  text-decoration: none;
  transition: all 0.2s ease;
}

.tag:hover {
  background: rgba(56, 189, 248, 0.2);
  transform: scale(1.05);
}

.license-info p {
  color: var(--text-tertiary);
  line-height: 1.6;
  margin: 0;
}

.related-section {
  margin-top: 4rem;
}

.related-section h2 {
  font-size: 2rem;
  font-weight: 700;
  margin: 0 0 2rem 0;
}

.related-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.5rem;
}

.related-card {
  background: var(--card-bg);
  border: 2px solid var(--border-color);
  border-radius: 12px;
  padding: 2rem;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s ease;
}

.related-card:hover {
  transform: translateY(-5px);
  border-color: var(--primary-color);
}

.related-card img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 50vh;
  gap: 1rem;
}

.spinner {
  width: 50px;
  height: 50px;
  border: 3px solid rgba(56, 189, 248, 0.2);
  border-top-color: #38bdf8;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

@media (max-width: 1024px) {
  .detail-content {
    grid-template-columns: 1fr;
  }
  
  .image-section {
    position: static;
  }
  
  .info-section {
    gap: 1.5rem;
    height: auto;
  }
  
  .related-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .related-grid {
    grid-template-columns: 1fr;
  }
}

.modal-license-note {
  font-size: 0.85rem;
  color: var(--text-secondary);
  margin: 1rem 0 0 0;
  text-align: center;
  line-height: 1.5;
}

/* Modal Styles */
.modal-backdrop {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: var(--card-bg);
  border: 1px solid var(--border-color);
  border-radius: 16px;
  padding: 2rem;
  max-width: 600px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
}

.modal-content h2 {
  margin-top: 0;
  margin-bottom: 1.5rem;
  font-size: 1.5rem;
  color: var(--text-primary);
}

.license-content {
  background: rgba(0, 0, 0, 0.2);
  padding: 1.5rem;
  border-radius: 8px;
  font-size: 0.9rem;
  color: var(--text-secondary);
  max-height: 300px;
  overflow-y: auto;
  margin-bottom: 2rem;
  border: 1px solid var(--border-color);
}

.license-content h4 {
  color: var(--text-primary);
  margin: 1rem 0 0.5rem 0;
  font-size: 1rem;
}

.license-content p {
  margin-bottom: 1rem;
  line-height: 1.6;
}

.license-content ul {
  padding-left: 1.5rem;
  margin-bottom: 1rem;
}

.license-content li {
  margin-bottom: 0.5rem;
  line-height: 1.5;
}

.license-content hr {
  border: none;
  border-top: 1px solid var(--border-color);
  margin: 1.5rem 0;
}

.modal-actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

.confirm-btn, .cancel-btn {
  padding: 0.75rem 1.5rem;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: 0.95rem;
  flex: 1;
}

.confirm-btn {
  background: var(--primary-color);
  color: white;
  border: none;
}

.confirm-btn:hover {
  filter: brightness(1.1);
  transform: translateY(-1px);
}

.cancel-btn {
  background: transparent;
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
}

.cancel-btn:hover {
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-primary);
}
</style>
