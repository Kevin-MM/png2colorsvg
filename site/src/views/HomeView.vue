<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'

const route = useRoute()
const images = ref([])
const allTags = ref([])
const searchQuery = ref('')
const selectedTag = ref('')

// Synonym mapping for semantic search
const tagSynonyms = {
  'person': ['people', 'human', 'man', 'woman', 'avatar', 'profile', 'user', 'account'],
  'people': ['person', 'human', 'man', 'woman', 'avatar', 'profile', 'user', 'account'],
  'avatar': ['person', 'people', 'profile', 'user', 'account'],
  'user': ['person', 'people', 'profile', 'account', 'avatar'],
  'profile': ['person', 'people', 'user', 'account', 'avatar'],
  'face': ['person', 'people', 'avatar', 'profile', 'head'],
  'logo': ['brand', 'symbol', 'icon', 'mark', 'emblem'],
  'brand': ['logo', 'company', 'business', 'corporate'],
  'icon': ['symbol', 'logo', 'mark', 'graphic'],
  'symbol': ['icon', 'logo', 'mark', 'sign'],
  'color': ['colorful', 'vibrant', 'bright', 'hue'],
  'colorful': ['color', 'vibrant', 'bright', 'multicolor'],
  'vibrant': ['colorful', 'bright', 'vivid', 'color'],
  'business': ['corporate', 'company', 'brand', 'professional'],
  'corporate': ['business', 'company', 'professional'],
  'company': ['business', 'corporate', 'brand'],
  'happy': ['smile', 'cheerful', 'joyful', 'positive'],
  'sad': ['unhappy', 'crying', 'disappointed'],
  'angry': ['mad', 'furious', 'upset']
}

// Simple fuzzy match function
function fuzzyMatch(str1, str2, threshold = 0.6) {
  str1 = str1.toLowerCase()
  str2 = str2.toLowerCase()
  
  // Exact match or substring
  if (str1 === str2 || str1.includes(str2) || str2.includes(str1)) return true
  
  // Levenshtein distance for fuzzy matching
  const matrix = []
  for (let i = 0; i <= str2.length; i++) {
    matrix[i] = [i]
  }
  for (let j = 0; j <= str1.length; j++) {
    matrix[0][j] = j
  }
  for (let i = 1; i <= str2.length; i++) {
    for (let j = 1; j <= str1.length; j++) {
      if (str2.charAt(i - 1) === str1.charAt(j - 1)) {
        matrix[i][j] = matrix[i - 1][j - 1]
      } else {
        matrix[i][j] = Math.min(
          matrix[i - 1][j - 1] + 1,
          matrix[i][j - 1] + 1,
          matrix[i - 1][j] + 1
        )
      }
    }
  }
  
  const maxLen = Math.max(str1.length, str2.length)
  const similarity = 1 - matrix[str2.length][str1.length] / maxLen
  return similarity >= threshold
}

// Semantic tag matching
function matchesSemantically(tag, query) {
  const tagLower = tag.toLowerCase()
  const queryLower = query.toLowerCase()
  
  // Direct match or substring
  if (tagLower.includes(queryLower)) return true
  
  // Check synonyms
  const synonyms = tagSynonyms[queryLower] || []
  for (const syn of synonyms) {
    if (tagLower.includes(syn) || fuzzyMatch(tagLower, syn)) return true
  }
  
  // Check if query is a synonym of the tag
  const tagSyns = tagSynonyms[tagLower] || []
  if (tagSyns.some(syn => syn.includes(queryLower) || fuzzyMatch(syn, queryLower))) return true
  
  // Fuzzy match as fallback
  return fuzzyMatch(tagLower, queryLower)
}

async function loadImages() {
  try {
    const [imagesRes, popularTagsRes] = await Promise.all([
      axios.get('/api/images'),
      axios.get('/api/popular-tags?limit=8')
    ])
    images.value = imagesRes.data
    allTags.value = popularTagsRes.data
  } catch (error) {
    console.error('Error fetching data:', error)
  }
}

onMounted(async () => {
  await loadImages()
  // Check if there's a tag in the URL query params
  if (route.query.tag) {
    searchByTag(route.query.tag)
  }
})

// Watch for changes in route query params
watch(() => route.query.tag, (newTag) => {
  if (newTag) {
    searchByTag(newTag)
  } else if (!newTag && selectedTag.value) {
    clearSearch()
  }
})

const filteredImages = computed(() => {
  let filtered = images.value

  // Filter by selected tag
  if (selectedTag.value) {
    filtered = filtered.filter(img => 
      img.tags && img.tags.some(tag => tag.name === selectedTag.value)
    )
  }

  // Filter by search query (semantic search through tags)
  if (searchQuery.value.trim()) {
    const query = searchQuery.value.trim()
    filtered = filtered.filter(img => 
      img.tags && img.tags.some(tag => matchesSemantically(tag.name, query))
    )
  }

  return filtered
})

async function searchByTag(tag) {
  // Populate the search box instead of using selectedTag
  searchQuery.value = tag
  selectedTag.value = ''
  await loadImages()
}

function performSearch() {
  // Search is handled reactively by the filteredImages computed property
  // This function can be used if we want to add analytics or other side effects
  selectedTag.value = '' // Clear selected tag when searching
}

async function clearSearch() {
  selectedTag.value = ''
  searchQuery.value = ''
  // No need to reload - reactive filtering handles it
}
</script>

<template>
  <main>
    <!-- Hero Section -->
    <section class="hero">
      <div class="hero-content">
        <h1 class="hero-title">Discover Premium SVG Logos</h1>
        <p class="hero-subtitle">Thousands of high-quality, free-to-use logos for your projects</p>
        
        <!-- Search Bar -->
        <div class="search-container">
          <input 
            v-model="searchQuery" 
            type="text" 
            placeholder="Search by tag..."
            class="search-input"
          />
          <button 
            v-if="searchQuery"
            @click="clearSearch"
            class="clear-search-btn"
            aria-label="Clear search"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="18" y1="6" x2="6" y2="18"></line>
              <line x1="6" y1="6" x2="18" y2="18"></line>
            </svg>
          </button>
        </div>

        <!-- Popular Tags -->
        <div class="popular-tags">
          <span class="tags-label">Popular:</span>
          <button 
            v-for="tag in allTags.slice(0, 8)" 
            :key="tag"
            @click="searchByTag(tag)"
            class="tag-pill"
          >
            {{ tag }}
          </button>
        </div>
      </div>
    </section>

    <!-- Image Grid -->
    <section class="gallery-section">
      <div class="gallery-header">
        <h2>Browse Logos</h2>
      </div>
      
      <div class="grid" v-if="filteredImages.length > 0">
        <div v-for="image in filteredImages" :key="image.id" class="image-card">
          <router-link :to="{ name: 'detail', params: { id: image.id } }">
            <div class="image-wrapper">
              <img :src="image.url" :alt="image.filename" loading="lazy" />
            </div>
          </router-link>
        </div>
      </div>

      <div v-else class="no-results">
        <p>No logos found. Try a different search.</p>
      </div>
    </section>
  </main>
</template>

<style scoped>
main {
  flex: 1;
}

.hero {
  background: linear-gradient(135deg, rgba(56, 189, 248, 0.08) 0%, rgba(129, 140, 248, 0.08) 100%);
  padding: 4rem 2rem;
  text-align: center;
  border-bottom: 1px solid var(--border-color);
}

.hero-content {
  max-width: 900px;
  margin: 0 auto;
}

.hero-title {
  font-size: 3rem;
  font-weight: 900;
  margin: 0 0 1rem 0;
  background: linear-gradient(to right, #38bdf8, #818cf8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  line-height: 1.2;
}

.hero-subtitle {
  font-size: 1.25rem;
  color: var(--text-tertiary);
  margin: 0 0 2rem 0;
  font-weight: 400;
}

.search-container {
  position: relative;
  max-width: 600px;
  margin: 0 auto 2rem;
}

.search-input {
  width: 100%;
  padding: 1rem 3rem 1rem 1.5rem;
  background: var(--card-bg);
  border: 2px solid var(--border-color);
  border-radius: 12px;
  color: var(--text-primary);
  font-size: 1rem;
  transition: all 0.3s ease;
}

.search-input:focus {
  outline: none;
  border-color: var(--primary-color);
  box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.1);
}

.clear-search-btn {
  position: absolute;
  right: 0.75rem;
  top: 50%;
  transform: translateY(-50%);
  background: none;
  border: none;
  color: var(--text-secondary);
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: all 0.2s ease;
}

.clear-search-btn:hover {
  background: var(--card-bg-hover);
  color: var(--text-primary);
}

.popular-tags {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  justify-content: center;
  align-items: center;
}

.tags-label {
  color: #94a3b8;
  font-weight: 600;
  font-size: 0.9rem;
}

.tag-pill {
  padding: 0.5rem 1rem;
  background: var(--tag-bg);
  border: 2px solid var(--tag-border);
  border-radius: 9999px;
  color: var(--tag-text);
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.tag-pill:hover {
  background: var(--tag-bg-active);
  transform: scale(1.05);
  border-color: var(--tag-border-active);
}

.clear-tag {
  background: rgba(239, 68, 68, 0.1);
  border-color: rgba(239, 68, 68, 0.2);
  color: #ef4444;
}

.clear-tag:hover {
  background: rgba(239, 68, 68, 0.2);
}

.gallery-section {
  max-width: 1280px;
  margin: 0 auto;
  padding: 3rem 2rem;
}

.gallery-header {
  margin-bottom: 2rem;
}

.gallery-header h2 {
  font-size: 2rem;
  font-weight: 700;
  margin: 0;
}

.result-count {
  color: #94a3b8;
  font-size: 0.95rem;
  margin: 0;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 1.5rem;
}

.image-card {
  background: var(--card-bg);
  backdrop-filter: blur(12px);
  border: 2px solid var(--border-color);
  border-radius: 12px;
  overflow: hidden;
  transition: all 0.3s ease;
}

.image-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
  border-color: var(--primary-color);
}

.image-wrapper {
  padding: 2rem;
  background: var(--card-bg-alt);
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.image-wrapper img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.card-info {
  padding: 1rem;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.image-name {
  margin: 0;
  font-size: 0.9rem;
  color: #cbd5e1;
  font-weight: 500;
  text-align: center;
  text-transform: capitalize;
}

.no-results {
  text-align: center;
  padding: 4rem 2rem;
  color: #94a3b8;
}

@media (max-width: 768px) {
  .hero-title {
    font-size: 2rem;
  }
  
  .search-container {
    flex-direction: column;
  }
  
  .grid {
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 1rem;
  }
}
</style>
