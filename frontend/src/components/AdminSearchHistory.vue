<template>
  <div>
    <!-- Header -->
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 18px; flex-wrap: wrap; gap: 12px;">
      <div>
        <h2 style="font-size: 1.4rem;">RM Search Done History (Flow 1)</h2>
        <p style="color: var(--text-muted); font-size: 0.88rem;">
          Real-time audit of every vehicle &amp; mobile search across all Relationship Managers.
        </p>
      </div>
      <button class="icon-btn" @click="fetchHistory" :disabled="loading">
        🔄 Refresh History
      </button>
    </div>

    <!-- Summary KPI Cards -->
    <div class="sh-kpi-grid">
      <div class="glass-panel sh-kpi-card">
        <span class="sh-kpi-label">Total Searches</span>
        <span class="sh-kpi-val">{{ summary.total_searches.toLocaleString() }}</span>
      </div>
      <div class="glass-panel sh-kpi-card">
        <span class="sh-kpi-label">Found in Database</span>
        <span class="sh-kpi-val" style="color: #059669;">{{ summary.found_count.toLocaleString() }}</span>
      </div>
      <div class="glass-panel sh-kpi-card">
        <span class="sh-kpi-label">Not Available</span>
        <span class="sh-kpi-val" style="color: #dc2626;">{{ summary.not_found_count.toLocaleString() }}</span>
      </div>
      <div class="glass-panel sh-kpi-card">
        <span class="sh-kpi-label">Unique Vehicles / Mobiles</span>
        <span class="sh-kpi-val" style="color: #2563eb;">{{ summary.unique_queries.toLocaleString() }}</span>
      </div>
    </div>

    <!-- Filters Bar -->
    <div class="glass-panel" style="padding: 16px; margin-bottom: 18px;">
      <div class="sh-filter-grid">
        <div>
          <label class="sh-filter-label">Search Car / Mobile</label>
          <input
            v-model="filters.query"
            type="text"
            class="modal-input"
            placeholder="e.g. MH12SM5430 or 9850..."
            @keyup.enter="applyFilters"
          />
        </div>

        <div>
          <label class="sh-filter-label">RM (Relationship Manager)</label>
          <select v-model="filters.user_id" class="modal-select" @change="applyFilters">
            <option value="">All RMs</option>
            <option v-for="u in usersList" :key="u.id" :value="String(u.id)">
              {{ u.display_name || u.email }} ({{ u.email }})
            </option>
          </select>
        </div>

        <div>
          <label class="sh-filter-label">Status (Found / Not Found)</label>
          <select v-model="filters.found" class="modal-select" @change="applyFilters">
            <option value="all">All Searches</option>
            <option value="found">Found Only</option>
            <option value="not_found">Not Available Only</option>
          </select>
        </div>

        <div>
          <label class="sh-filter-label">From Date (IST)</label>
          <input v-model="filters.date_from" type="date" class="modal-input" @change="applyFilters" />
        </div>

        <div>
          <label class="sh-filter-label">To Date (IST)</label>
          <input v-model="filters.date_to" type="date" class="modal-input" @change="applyFilters" />
        </div>

        <div style="display: flex; align-items: flex-end; gap: 8px;">
          <button class="primary-btn" style="flex: 1; justify-content: center;" @click="applyFilters">
            Filter
          </button>
          <button class="icon-btn" @click="resetFilters">Reset</button>
        </div>
      </div>
    </div>

    <!-- History Table -->
    <div class="glass-panel" style="overflow-x: auto;">
      <table class="data-table">
        <thead>
          <tr>
            <th>Date &amp; Time Captured (IST)</th>
            <th>Car / Mobile Searched</th>
            <th>Searched By (RM)</th>
            <th>Found / Not Found Status</th>
            <th style="text-align: center;">Times Searched in CRM</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="5" style="text-align: center; padding: 36px; color: var(--text-muted);">
              Loading search history...
            </td>
          </tr>
          <tr v-else-if="rows.length === 0">
            <td colspan="5" style="text-align: center; padding: 36px; color: var(--text-muted);">
              No search history matches the selected filters.
            </td>
          </tr>
          <tr v-else v-for="row in rows" :key="row.id">
            <td style="font-size: 0.85rem; color: #334155; white-space: nowrap;">
              {{ formatIstDateTime(row.created_at) }}
            </td>
            <td>
              <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                <span class="sh-query-badge">{{ row.normalized_query }}</span>
                <span class="sh-type-tag">{{ row.search_type === 'mobile' ? '📱 Mobile' : '🚗 Vehicle' }}</span>
              </div>
              <div
                v-if="row.raw_query && row.raw_query.toUpperCase() !== row.normalized_query"
                style="font-size: 0.75rem; color: #64748b; margin-top: 3px;"
              >
                Typed as: "{{ row.raw_query }}"
              </div>
            </td>
            <td>
              <div style="font-weight: 600; color: #0f172a;">{{ row.rm_name }}</div>
              <div style="font-size: 0.76rem; color: #64748b;">{{ row.rm_email }}</div>
            </td>
            <td>
              <span
                class="sh-status-pill"
                :class="row.found ? 'found' : 'not-found'"
              >
                {{ row.found ? `✓ Found (${row.matched_count})` : '✕ Not Available' }}
              </span>
            </td>
            <td style="text-align: center;">
              <span
                class="sh-repeat-badge"
                :class="{ hot: row.times_searched > 1 }"
                :title="`Searched ${row.times_searched} time(s) across CRM`"
              >
                {{ row.times_searched }}x
              </span>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- Pagination -->
      <div v-if="totalPages > 1" class="sh-pagination">
        <span style="font-size: 0.85rem; color: #64748b;">
          Showing page {{ page }} of {{ totalPages }} ({{ total.toLocaleString() }} entries)
        </span>
        <div style="display: flex; gap: 8px;">
          <button class="icon-btn" :disabled="page <= 1" @click="goToPage(page - 1)">← Previous</button>
          <button class="icon-btn" :disabled="page >= totalPages" @click="goToPage(page + 1)">Next →</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { formatIstDateTime } from '../utils/crmStyles'

const props = defineProps({
  token: { type: String, required: true },
  apiBase: { type: String, default: '' },
  usersList: { type: Array, default: () => [] },
})

const emit = defineEmits(['logout'])

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const limit = ref(50)
const totalPages = ref(1)
const summary = ref({
  total_searches: 0,
  found_count: 0,
  not_found_count: 0,
  unique_queries: 0,
})

const filters = ref({
  query: '',
  user_id: '',
  found: 'all',
  date_from: '',
  date_to: '',
})

const fetchHistory = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.append('page', page.value)
    params.append('limit', limit.value)
    params.append('found', filters.value.found)
    if (filters.value.user_id) params.append('user_id', filters.value.user_id)
    if (filters.value.date_from) params.append('date_from', filters.value.date_from)
    if (filters.value.date_to) params.append('date_to', filters.value.date_to)
    if (filters.value.query.trim()) params.append('query', filters.value.query.trim())

    const res = await fetch(`${props.apiBase}/api/admin/search-history?${params.toString()}`, {
      headers: { Authorization: `Bearer ${props.token}` },
    })
    if (res.status === 401 || res.status === 403) {
      emit('logout')
      return
    }
    const data = await res.json()
    rows.value = data.data || []
    total.value = data.total || 0
    totalPages.value = data.total_pages || 1
    if (data.summary) summary.value = data.summary
  } catch (err) {
    console.error('Search history error:', err)
  } finally {
    loading.value = false
  }
}

const applyFilters = () => {
  page.value = 1
  fetchHistory()
}

const resetFilters = () => {
  filters.value = { query: '', user_id: '', found: 'all', date_from: '', date_to: '' }
  page.value = 1
  fetchHistory()
}

const goToPage = (p) => {
  page.value = p
  fetchHistory()
}

onMounted(fetchHistory)

defineExpose({ fetchHistory })
</script>

<style scoped>
.sh-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 18px;
}

@media (max-width: 900px) {
  .sh-kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.sh-kpi-card {
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.sh-kpi-label {
  font-size: 0.78rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
}

.sh-kpi-val {
  font-size: 1.55rem;
  font-weight: 800;
  color: #0f172a;
}

.sh-filter-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
}

@media (max-width: 1100px) {
  .sh-filter-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 640px) {
  .sh-filter-grid {
    grid-template-columns: 1fr;
  }
}

.sh-filter-label {
  display: block;
  font-size: 0.75rem;
  font-weight: 700;
  color: #475569;
  margin-bottom: 4px;
}

.sh-query-badge {
  font-family: monospace;
  font-weight: 800;
  font-size: 0.9rem;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  color: #0f172a;
  padding: 2px 8px;
  border-radius: 6px;
}

.sh-type-tag {
  font-size: 0.72rem;
  color: #475569;
  font-weight: 600;
}

.sh-status-pill {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 700;
}

.sh-status-pill.found {
  background: #dcfce7;
  color: #166534;
}

.sh-status-pill.not-found {
  background: #fee2e2;
  color: #b91c1c;
}

.sh-repeat-badge {
  display: inline-block;
  min-width: 34px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 800;
  background: #f1f5f9;
  color: #475569;
}

.sh-repeat-badge.hot {
  background: #fef3c7;
  color: #92400e;
  border: 1px solid #fcd34d;
}

.sh-pagination {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 18px;
  border-top: 1px solid #e2e8f0;
  flex-wrap: wrap;
  gap: 10px;
}
</style>
