<template>
  <div class="mobile-search-container" :class="{ 'wide-crm': activeUserTab !== 'search' }">
    <!-- Top Mobile Header -->
    <header class="mobile-header">
      <div class="user-profile-badge">
        <div class="user-avatar">
          {{ userEmailInitial }}
        </div>
        <div class="user-info-text">
          <span class="user-email-text" :title="user?.email">{{ user?.display_name || user?.email }}</span>
          <span class="user-role-tag">{{ user?.role === 'admin' ? 'Administrator' : 'Relationship Manager (RM)' }}</span>
        </div>
      </div>

      <div class="mobile-header-actions">
        <!-- Switch to Admin View if User is Admin -->
        <button
          v-if="user?.role === 'admin'"
          class="icon-btn primary"
          title="Open Admin Management Portal"
          @click="$emit('switch-to-admin')"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
          <span class="mobile-hide">Admin</span>
        </button>

        <!-- Change Password Button -->
        <button
          class="icon-btn"
          title="Change Password"
          @click="showChangePassword = true"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
        </button>

        <!-- Logout Button -->
        <button
          class="icon-btn danger"
          title="Sign Out"
          @click="$emit('logout')"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
        </button>
      </div>
    </header>

    <!-- Flow 2 RM Navigation Bar: Search | Daily & Overdue Tasks | CRM Calling -->
    <nav class="rm-nav-bar">
      <button
        type="button"
        class="rm-nav-btn"
        :class="{ active: activeUserTab === 'search' }"
        @click="activeUserTab = 'search'"
      >
        <span>🔍 Search</span>
      </button>

      <button
        type="button"
        class="rm-nav-btn"
        :class="{ active: activeUserTab === 'tasks' }"
        @click="openTasksTab"
      >
        <span>🔥 Daily &amp; Overdue</span>
        <span v-if="taskCounts.overdue > 0" class="nav-count-badge danger" title="Overdue tasks">
          {{ taskCounts.overdue }}
        </span>
        <span v-if="taskCounts.daily > 0" class="nav-count-badge primary" title="Daily tasks today">
          {{ taskCounts.daily }}
        </span>
      </button>

      <button
        type="button"
        class="rm-nav-btn"
        :class="{ active: activeUserTab === 'crm' }"
        @click="openCrmTab"
      >
        <span>📞 CRM Calling</span>
        <span v-if="taskCounts.all > 0" class="nav-count-badge neutral">
          {{ taskCounts.all }}
        </span>
      </button>
    </nav>

    <!-- VIEW A: VEHICLE & MOBILE SEARCH -->
    <div v-show="activeUserTab === 'search'">
    <!-- Strict Vehicle & Mobile Search Box -->
    <div class="search-box-card">
      <form class="big-search-input-wrapper" @submit.prevent="handleSearch">
        <span class="big-search-icon">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        </span>
        <input
          v-model="searchQuery"
          type="text"
          class="big-search-input"
          placeholder="Enter Vehicle Number (e.g. MH12SM5430) or 10-digit Mobile..."
          autocomplete="off"
          autocorrect="off"
          spellcheck="false"
          @keyup.enter="handleSearch"
        />
        <button
          v-if="searchQuery"
          type="button"
          class="search-clear-btn"
          title="Clear search"
          @click="clearSearch"
        >
          ✕
        </button>
        <button
          type="submit"
          class="btn-search-action"
          :disabled="loading"
        >
          <span v-if="loading" class="spinner-small"></span>
          <span v-else>Search</span>
        </button>
      </form>

      <!-- Quick Example Chips -->
      <div class="quick-filter-bar">
        <span style="font-size: 0.76rem; color: #64748b; font-weight: 600; align-self: center; margin-right: 4px;">Examples:</span>
        <button
          type="button"
          class="filter-chip"
          @click="quickSearch('MH12SM5430')"
        >
          MH12SM5430
        </button>
        <button
          type="button"
          class="filter-chip"
          @click="quickSearch('MH 14 HZ 0747')"
        >
          MH 14 HZ 0747
        </button>
        <button
          type="button"
          class="filter-chip"
          @click="quickSearch('14HZ7')"
        >
          14HZ7
        </button>
        <button
          type="button"
          class="filter-chip"
          @click="quickSearch('9850139090')"
        >
          📱 9850139090
        </button>
      </div>
    </div>

    <!-- STATE 1: Initial Prompt (No Search Performed Yet) -->
    <div v-if="!hasSearched && !loading" class="search-hero-prompt">
      <div class="search-hero-icon">🚗</div>
      <h2 class="search-hero-title">Vehicle Lookup Portal</h2>
      <p class="search-hero-subtitle">
        Enter a vehicle registration number or 10-digit mobile number above. Found leads are automatically added to your CRM Calling list.
      </p>

      <div class="hero-tips-grid">
        <div class="hero-tip-card">
          <div class="tip-icon">⚡</div>
          <div class="tip-body">
            <strong>Auto-Capture to CRM</strong>
            <span>Matched leads are automatically added to CRM Calling</span>
          </div>
        </div>
        <div class="hero-tip-card">
          <div class="tip-icon">🔍</div>
          <div class="tip-body">
            <strong>Vehicle &amp; 10-Digit Mobile</strong>
            <span>Supports MH12SM5430, 14HZ7, or 9850139090</span>
          </div>
        </div>
        <div class="hero-tip-card">
          <div class="tip-icon">🔥</div>
          <div class="tip-body">
            <strong>Daily &amp; Overdue Tasks</strong>
            <span>Never miss a follow-up with live task reminders</span>
          </div>
        </div>
      </div>
    </div>

    <!-- STATE 2: Loading State -->
    <div v-else-if="loading" class="search-loading-state">
      <div class="search-spinner-circle"></div>
      <p class="loading-text">Searching vehicle records...</p>
    </div>

    <!-- STATE 3: No Results Found State -->
    <div v-else-if="hasSearched && records.length === 0" class="no-results-card">
      <div class="no-results-icon">❌</div>
      <h3 class="no-results-title">No Record Found</h3>
      <p class="no-results-query">
        No record matches "<strong>{{ lastQueriedText }}</strong>"
      </p>

      <div class="no-results-tips">
        <div class="tips-heading">Tips for searching:</div>
        <ul>
          <li>Enter a valid vehicle registration number (e.g., <strong>MH12SM5430</strong>, <strong>MH 12 SM 5430</strong>, or <strong>14HZ7</strong>).</li>
          <li>Or enter a <strong>10-digit mobile number</strong> (e.g., <strong>9850139090</strong> or <strong>+91 9850139090</strong>).</li>
          <li>General keywords, cities, or area names (e.g., "pune", "kharadi") are not permitted.</li>
        </ul>
      </div>

      <button class="btn btn-secondary" style="margin-top: 14px;" @click="clearSearch">
        Clear & Search Again
      </button>
    </div>

    <!-- STATE 4: Results Found State -->
    <div v-else class="results-container">
      <!-- Results Status Bar -->
      <div class="results-header-info">
        <span class="results-count-text">
          Vehicle Found: <strong>{{ totalCount.toLocaleString() }}</strong> record(s)
          <span class="latency-tag">({{ searchLatencyMs }}ms)</span>
        </span>

        <span v-if="totalPages > 1" style="font-size: 0.8rem; color: #64748b;">
          Page {{ page }} of {{ totalPages }}
        </span>
      </div>

      <!-- Results Cards List (Mobile-Optimized) -->
      <div class="cards-list">
        <div
          v-for="record in records"
          :key="record.id"
          class="record-mobile-card"
          @click="selectedRecord = record"
        >
          <!-- Card Header: Vehicle Model & Number Plate Badge -->
          <div class="card-top-row">
            <div class="vehicle-make-title">
              {{ record.make ? record.make + ' ' : '' }}{{ record.model_variant || 'Vehicle' }}
            </div>
            <div class="reg-no-plate-wrapper" @click.stop="copyText(record.reg_no, 'Vehicle Reg No')">
              <span class="reg-no-badge">{{ record.reg_no || 'NO REG' }}</span>
              <span class="plate-copy-icon" title="Copy Registration Number">📋</span>
            </div>
          </div>

          <!-- Owner Name -->
          <div class="owner-name-row">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color: var(--primary); flex-shrink: 0;"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
            <span class="owner-name-text">{{ record.name || 'Unknown Owner' }}</span>
          </div>

          <!-- Quick Details Badges (Pincode, RTO, Date) -->
          <div class="card-details-grid">
            <div class="card-detail-item">
              <span class="detail-label">RTO Code</span>
              <span class="detail-value">{{ record.rto || 'N/A' }}</span>
            </div>
            <div class="card-detail-item">
              <span class="detail-label">Pincode</span>
              <span class="detail-value">{{ record.pincode || 'N/A' }}</span>
            </div>
            <div class="card-detail-item" v-if="record.reg_date">
              <span class="detail-label">Reg Date</span>
              <span class="detail-value">{{ record.reg_date }}</span>
            </div>
          </div>

          <!-- Full Address -->
          <div v-if="record.address" class="card-address-row">
            <span class="address-pin-icon">📍</span>
            <span class="address-text">{{ record.address }}</span>
          </div>

          <!-- Call, Copy & CRM Calling Actions -->
          <div class="card-action-bar" @click.stop>
            <a
              v-if="record.mobile"
              :href="`tel:${record.mobile}`"
              class="call-btn"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></svg>
              <span>Call {{ record.mobile }}</span>
            </a>
            <button
              v-if="record.mobile"
              type="button"
              class="copy-btn"
              title="Copy phone number"
              @click="copyPhone(record.mobile)"
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
              <span>Copy</span>
            </button>
            <button
              v-if="leadMap[(record.reg_no || '').toUpperCase()]"
              type="button"
              class="crm-added-btn"
              @click="openCrmTab"
            >
              ✓ In CRM Calling
            </button>
            <button
              v-else-if="user?.role !== 'admin'"
              type="button"
              class="crm-add-btn"
              @click="addManualToCrm(record)"
            >
              + Add to Calling
            </button>
            <button
              type="button"
              class="btn-detail-link"
              title="View all record details"
              @click="selectedRecord = record"
            >
              Details
            </button>
          </div>
        </div>
      </div>

      <!-- Mobile Pagination Bar -->
      <div v-if="totalPages > 1" class="mobile-pagination-bar">
        <button
          class="icon-btn"
          :disabled="page <= 1 || loading"
          @click="goToPage(page - 1)"
        >
          ← Previous
        </button>
        <span class="pagination-page-indicator">
          {{ page }} / {{ totalPages }}
        </span>
        <button
          class="icon-btn"
          :disabled="page >= totalPages || loading"
          @click="goToPage(page + 1)"
        >
          Next →
        </button>
      </div>
    </div>
    </div>

    <!-- VIEW B & C: DAILY/OVERDUE TASKS & CRM CALLING (FLOW 2) -->
    <div v-if="activeUserTab === 'tasks' || activeUserTab === 'crm'" style="margin-top: 4px;">
      <CrmCallingView
        ref="crmCallingRef"
        :token="token"
        :api-base="apiBase"
        :is-admin-view="false"
        :initial-bucket="crmInitialBucket"
        @logout="$emit('logout')"
        @show-toast="(m, t) => $emit('show-toast', m, t)"
        @counts-updated="onTaskCountsUpdated"
      />
    </div>

    <!-- Modals -->
    <RecordDetailModal
      v-if="selectedRecord"
      :record="selectedRecord"
      @close="selectedRecord = null"
      @copied="$emit('show-toast', $event, 'success')"
    />

    <ChangePasswordModal
      v-if="showChangePassword"
      :token="token"
      :api-base="apiBase"
      @close="showChangePassword = false"
      @success="$emit('show-toast', $event, 'success')"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import RecordDetailModal from './RecordDetailModal.vue'
import ChangePasswordModal from './ChangePasswordModal.vue'
import CrmCallingView from './CrmCallingView.vue'

const props = defineProps({
  token: { type: String, required: true },
  user: { type: Object, default: () => ({}) },
  apiBase: { type: String, default: '' }
})

const emit = defineEmits(['logout', 'switch-to-admin', 'show-toast'])

const activeUserTab = ref('search') // 'search' | 'tasks' | 'crm'
const crmInitialBucket = ref('all')
const crmCallingRef = ref(null)
const taskCounts = ref({ all: 0, overdue: 0, daily: 0, uncalled: 0, closed: 0 })
const leadMap = ref({})

const searchQuery = ref('')
const lastQueriedText = ref('')
const hasSearched = ref(false)

const records = ref([])
const totalCount = ref(0)
const totalPages = ref(1)
const page = ref(1)
const limit = ref(50)
const loading = ref(false)
const searchLatencyMs = ref(0)

const selectedRecord = ref(null)
const showChangePassword = ref(false)

const userEmailInitial = computed(() => {
  return (props.user?.display_name || props.user?.email || 'U').charAt(0).toUpperCase()
})

const onTaskCountsUpdated = (c) => {
  if (c) taskCounts.value = c
}

const fetchTaskCounts = async () => {
  try {
    const res = await fetch(`${props.apiBase}/api/crm/leads?task_bucket=all&limit=1`, {
      headers: { Authorization: `Bearer ${props.token}` }
    })
    if (res.ok) {
      const data = await res.json()
      if (data.counts) taskCounts.value = data.counts
    }
  } catch (err) {
    console.error('Failed to fetch task counts', err)
  }
}

const openTasksTab = () => {
  crmInitialBucket.value = taskCounts.value.overdue > 0 ? 'overdue' : 'daily'
  activeUserTab.value = 'tasks'
  if (crmCallingRef.value) {
    crmCallingRef.value.selectBucket(crmInitialBucket.value)
  }
}

const openCrmTab = () => {
  crmInitialBucket.value = 'all'
  activeUserTab.value = 'crm'
  if (crmCallingRef.value) {
    crmCallingRef.value.selectBucket('all')
  }
}

const isMobileNumber = (text) => {
  if (!text) return false
  const digits = text.replace(/\D/g, '')
  const hasLetters = /[A-Za-z]/.test(text)
  return !hasLetters && (
    digits.length === 10 ||
    (digits.length === 11 && digits.startsWith('0')) ||
    (digits.length === 12 && digits.startsWith('91'))
  )
}

const handleSearch = () => {
  const q = searchQuery.value.trim()

  if (!q) {
    emit('show-toast', 'Please enter a vehicle number or 10-digit mobile number.', 'error')
    return
  }

  const clean = q.replace(/[^A-Za-z0-9]/g, '').toUpperCase()
  const digitsOnly = q.replace(/\D/g, '')
  const hasDigits = /\d/.test(clean)
  const hasLetters = /[A-Z]/.test(clean)

  const is10DigitMobile = !hasLetters && (
    digitsOnly.length === 10 ||
    (digitsOnly.length === 11 && digitsOnly.startsWith('0')) ||
    (digitsOnly.length === 12 && digitsOnly.startsWith('91'))
  )
  const isVehicleFormat = (clean.length >= 4 && hasDigits && hasLetters)

  if (!is10DigitMobile && !isVehicleFormat) {
    if (digitsOnly.length > 0 && !hasLetters && digitsOnly.length !== 10) {
      emit('show-toast', 'Mobile search requires a 10-digit number.', 'error')
    } else {
      emit('show-toast', 'Please enter a valid vehicle number or 10-digit mobile number.', 'error')
    }
    records.value = []
    totalCount.value = 0
    hasSearched.value = true
    lastQueriedText.value = q
    return
  }

  hasSearched.value = true
  lastQueriedText.value = q
  page.value = 1
  fetchSearchResults()
}

const quickSearch = (term) => {
  searchQuery.value = term
  page.value = 1
  handleSearch()
}

const clearSearch = () => {
  searchQuery.value = ''
  records.value = []
  totalCount.value = 0
  hasSearched.value = false
  page.value = 1
}

const goToPage = (p) => {
  page.value = p
  fetchSearchResults()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const copyPhone = (phone) => {
  navigator.clipboard.writeText(phone)
  emit('show-toast', `Copied ${phone} to clipboard!`, 'success')
}

const copyText = (text, label) => {
  if (!text) return
  navigator.clipboard.writeText(text)
  emit('show-toast', `Copied ${label}: ${text}`, 'success')
}

const fetchSearchResults = async () => {
  loading.value = true
  const t0 = performance.now()
  try {
    const params = new URLSearchParams()
    if (searchQuery.value.trim()) params.append('query', searchQuery.value.trim())
    params.append('page', page.value)
    params.append('limit', limit.value)

    const res = await fetch(`${props.apiBase}/api/search?${params.toString()}`, {
      headers: {
        'Authorization': `Bearer ${props.token}`
      }
    })

    if (res.status === 401 || res.status === 403) {
      emit('logout')
      return
    }

    const data = await res.json()
    records.value = data.data || []
    totalCount.value = data.total || 0
    totalPages.value = data.total_pages || 1
    leadMap.value = (data.crm_meta && data.crm_meta.lead_map) ? data.crm_meta.lead_map : {}
    if (data.latency_ms !== undefined) {
      searchLatencyMs.value = data.latency_ms
    } else {
      const t1 = performance.now()
      searchLatencyMs.value = Math.round(t1 - t0)
    }

    // Trigger toast notification based on result
    if (records.value.length === 0) {
      emit('show-toast', `No record found for "${lastQueriedText.value}".`, 'error')
    } else {
      const addedCnt = (data.crm_meta && data.crm_meta.auto_added_reg_nos) ? data.crm_meta.auto_added_reg_nos.length : 0
      const isMobile = isMobileNumber(lastQueriedText.value)
      if (isMobile) {
        emit('show-toast', `Found ${totalCount.value} record(s) for mobile ${lastQueriedText.value}${addedCnt ? ' • Added to CRM' : ''}`, 'success')
      } else {
        emit('show-toast', `Vehicle found: ${records.value[0].reg_no}${addedCnt ? ' • Added to CRM Calling' : ''}`, 'success')
      }
      fetchTaskCounts()
    }
  } catch (err) {
    console.error('Search error:', err)
    emit('show-toast', 'Error searching database.', 'error')
  } finally {
    loading.value = false
  }
}

const addManualToCrm = async (record) => {
  try {
    const res = await fetch(`${props.apiBase}/api/crm/leads`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${props.token}`
      },
      body: JSON.stringify(record)
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail || 'Failed to add lead')
    const reg = (record.reg_no || '').toUpperCase()
    leadMap.value = { ...leadMap.value, [reg]: data.lead_id }
    emit('show-toast', `Added ${reg} to CRM Calling!`, 'success')
    fetchTaskCounts()
  } catch (err) {
    emit('show-toast', err.message, 'error')
  }
}

onMounted(fetchTaskCounts)
</script>

<style scoped>
.btn-search-action {
  background: var(--primary);
  color: white;
  border: none;
  border-radius: var(--radius-md);
  padding: 10px 20px;
  font-weight: 700;
  font-size: 0.95rem;
  cursor: pointer;
  margin-left: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  white-space: nowrap;
  transition: all 0.15s ease;
}

.btn-search-action:hover {
  background: var(--primary-hover);
}

.spinner-small {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.4);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

/* Hero Initial Prompt */
.search-hero-prompt {
  text-align: center;
  padding: 40px 20px 32px;
  background: #ffffff;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color);
  box-shadow: var(--shadow-sm);
  margin-top: 8px;
}

.search-hero-icon {
  font-size: 3.5rem;
  line-height: 1;
  margin-bottom: 12px;
}

.search-hero-title {
  font-size: 1.4rem;
  font-weight: 800;
  color: #0f172a;
  margin-bottom: 8px;
}

.search-hero-subtitle {
  font-size: 0.92rem;
  color: #64748b;
  max-width: 440px;
  margin: 0 auto 24px;
  line-height: 1.45;
}

.hero-tips-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
  text-align: left;
  max-width: 480px;
  margin: 0 auto;
}

.hero-tip-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: #f8fafc;
  border-radius: var(--radius-md);
  border: 1px solid #e2e8f0;
}

.tip-icon {
  font-size: 1.5rem;
  flex-shrink: 0;
}

.tip-body {
  display: flex;
  flex-direction: column;
}

.tip-body strong {
  font-size: 0.9rem;
  color: #1e293b;
}

.tip-body span {
  font-size: 0.78rem;
  color: #64748b;
  line-height: 1.3;
}

/* Loading State */
.search-loading-state {
  text-align: center;
  padding: 50px 20px;
  background: #ffffff;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-color);
}

.search-spinner-circle {
  width: 44px;
  height: 44px;
  border: 4px solid #e2e8f0;
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 0.9s linear infinite;
  margin: 0 auto 16px;
}

.loading-text {
  font-size: 0.95rem;
  font-weight: 600;
  color: #475569;
}

/* No Results Found State */
.no-results-card {
  background: #ffffff;
  border-radius: var(--radius-lg);
  border: 1px solid #fed7aa;
  padding: 32px 20px;
  text-align: center;
  box-shadow: var(--shadow-sm);
  margin-top: 8px;
}

.no-results-icon {
  font-size: 3rem;
  line-height: 1;
  margin-bottom: 12px;
}

.no-results-title {
  font-size: 1.3rem;
  font-weight: 800;
  color: #9a3412;
  margin-bottom: 6px;
}

.no-results-query {
  font-size: 0.92rem;
  color: #475569;
  margin-bottom: 20px;
}

.no-results-tips {
  background: #fff7ed;
  border: 1px solid #ffedd5;
  border-radius: var(--radius-md);
  padding: 16px 20px;
  text-align: left;
  max-width: 440px;
  margin: 0 auto;
}

.tips-heading {
  font-size: 0.82rem;
  font-weight: 700;
  color: #c2410c;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-bottom: 8px;
}

.no-results-tips ul {
  margin: 0;
  padding-left: 20px;
  font-size: 0.85rem;
  color: #7c2d12;
  line-height: 1.5;
}

/* Plate badge with copy icon */
.reg-no-plate-wrapper {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  cursor: pointer;
}

.plate-copy-icon {
  font-size: 0.85rem;
  opacity: 0.6;
  transition: opacity 0.15s ease;
}

.reg-no-plate-wrapper:hover .plate-copy-icon {
  opacity: 1;
}

.latency-tag {
  font-weight: 500;
  color: #059669;
  font-size: 0.8rem;
  background: #ecfdf5;
  padding: 2px 6px;
  border-radius: 4px;
  border: 1px solid #a7f3d0;
  margin-left: 6px;
}

.owner-name-text {
  font-size: 1.05rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: 0.01em;
}

.card-address-row {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 0.82rem;
  color: #475569;
  line-height: 1.4;
  margin-bottom: 12px;
  background: #f8fafc;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
}

.address-pin-icon {
  font-size: 0.95rem;
  flex-shrink: 0;
}

.btn-detail-link {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  padding: 9px 14px;
  border-radius: var(--radius-md);
  font-weight: 600;
  font-size: 0.85rem;
  cursor: pointer;
  white-space: nowrap;
}

.btn-detail-link:hover {
  background: #f1f5f9;
  border-color: #94a3b8;
}

.mobile-pagination-bar {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  margin-top: 24px;
  padding-bottom: 16px;
}

.pagination-page-indicator {
  font-size: 0.85rem;
  font-weight: 700;
  color: #334155;
}

@keyframes spin {
  100% { transform: rotate(360deg); }
}

@media (max-width: 480px) {
  .mobile-hide {
    display: none;
  }
  .card-action-bar {
    flex-wrap: wrap;
  }
  .call-btn {
    width: 100%;
    order: 1;
  }
  .copy-btn {
    flex: 1;
    order: 2;
  }
  .btn-detail-link {
    flex: 1;
    order: 3;
  }
}

.mobile-search-container.wide-crm {
  max-width: 1180px;
}

.rm-nav-bar {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  padding: 5px;
  border-radius: 12px;
  margin-bottom: 14px;
}

.rm-nav-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 9px 10px;
  border-radius: 9px;
  font-size: 0.85rem;
  font-weight: 600;
  color: #475569;
  background: transparent;
  white-space: nowrap;
}

.rm-nav-btn:hover {
  background: rgba(255, 255, 255, 0.7);
  color: #0f172a;
}

.rm-nav-btn.active {
  background: #ffffff;
  color: #2563eb;
  font-weight: 700;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
}

.nav-count-badge {
  font-size: 0.7rem;
  font-weight: 800;
  padding: 1px 7px;
  border-radius: 999px;
  line-height: 1.4;
}

.nav-count-badge.danger {
  background: #dc2626;
  color: #ffffff;
}

.nav-count-badge.primary {
  background: #2563eb;
  color: #ffffff;
}

.nav-count-badge.neutral {
  background: #e2e8f0;
  color: #334155;
}

.crm-added-btn {
  background: #dcfce7;
  color: #166534;
  border: 1px solid #86efac;
  padding: 9px 12px;
  border-radius: var(--radius-md);
  font-weight: 700;
  font-size: 0.82rem;
  white-space: nowrap;
}

.crm-added-btn:hover {
  background: #bbf7d0;
}

.crm-add-btn {
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #bfdbfe;
  padding: 9px 12px;
  border-radius: var(--radius-md);
  font-weight: 700;
  font-size: 0.82rem;
  white-space: nowrap;
}

.crm-add-btn:hover {
  background: #dbeafe;
}

@media (max-width: 560px) {
  .rm-nav-bar {
    grid-template-columns: 1fr;
  }
}
</style>