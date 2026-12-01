<template>
  <div class="crm-calling-wrapper">
    <!-- Top Task Summary Cards (Overdue + Daily Tasks + Pending First Call + All) -->
    <div class="task-buckets-grid">
      <button
        type="button"
        class="bucket-card overdue"
        :class="{ active: activeBucket === 'overdue' }"
        @click="selectBucket('overdue')"
      >
        <div class="bucket-top">
          <span class="bucket-title">⚠️ Overdue Tasks</span>
          <span class="bucket-count">{{ counts.overdue }}</span>
        </div>
        <span class="bucket-sub">Missed follow-ups needing immediate call</span>
      </button>

      <button
        type="button"
        class="bucket-card daily"
        :class="{ active: activeBucket === 'daily' }"
        @click="selectBucket('daily')"
      >
        <div class="bucket-top">
          <span class="bucket-title">📅 Daily Tasks (Today)</span>
          <span class="bucket-count">{{ counts.daily }}</span>
        </div>
        <span class="bucket-sub">Follow-ups scheduled for today</span>
      </button>

      <button
        type="button"
        class="bucket-card uncalled"
        :class="{ active: activeBucket === 'uncalled' }"
        @click="selectBucket('uncalled')"
      >
        <div class="bucket-top">
          <span class="bucket-title">🆕 Pending First Call</span>
          <span class="bucket-count">{{ counts.uncalled }}</span>
        </div>
        <span class="bucket-sub">Auto-added leads awaiting first call</span>
      </button>

      <button
        type="button"
        class="bucket-card all"
        :class="{ active: activeBucket === 'all' }"
        @click="selectBucket('all')"
      >
        <div class="bucket-top">
          <span class="bucket-title">📋 All CRM Leads</span>
          <span class="bucket-count">{{ counts.all }}</span>
        </div>
        <span class="bucket-sub">Complete calling list ({{ counts.closed }} closed)</span>
      </button>
    </div>

    <!-- Highlight Alert Banner if Overdue Tasks Exist -->
    <div
      v-if="counts.overdue > 0 && activeBucket !== 'overdue'"
      class="overdue-alert-banner"
      @click="selectBucket('overdue')"
    >
      <div>
        <strong>⚠️ {{ counts.overdue }} Overdue Follow-up{{ counts.overdue > 1 ? 's' : '' }}!</strong>
        <span> Tap here to review and clear overdue calls first.</span>
      </div>
      <span class="overdue-banner-cta">View Overdue →</span>
    </div>

    <!-- Filters Card -->
    <div class="glass-panel crm-filters-card">
      <div class="crm-filters-top">
        <input
          v-model="filters.query"
          type="text"
          class="modal-input"
          style="flex: 1; min-width: 200px;"
          placeholder="Search Reg No, Lead Name, Mobile, Address..."
          @keyup.enter="applyFilters"
        />
        <button type="button" class="icon-btn" @click="showAdvancedFilters = !showAdvancedFilters">
          🎛️ {{ showAdvancedFilters ? 'Hide Filters' : 'More Filters' }}
          <span v-if="activeFilterCount > 0" class="filter-badge-count">{{ activeFilterCount }}</span>
        </button>
        <button type="button" class="primary-btn" @click="applyFilters">Search</button>
        <button v-if="activeFilterCount > 0 || filters.query" type="button" class="icon-btn" @click="resetFilters">
          Reset
        </button>
      </div>

      <div v-if="showAdvancedFilters" class="crm-adv-filters-grid">
        <div v-if="isAdminView">
          <label class="crm-flabel">RM (Caller)</label>
          <select v-model="filters.user_id" class="modal-select" @change="applyFilters">
            <option value="">All RMs</option>
            <option v-for="u in usersList" :key="u.id" :value="String(u.id)">
              {{ u.display_name || u.email }}
            </option>
          </select>
        </div>

        <div>
          <label class="crm-flabel">Call Status</label>
          <select v-model="filters.call_status" class="modal-select" @change="applyFilters">
            <option value="">All Call Status</option>
            <option v-for="opt in CALL_STATUS_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
          </select>
        </div>

        <div>
          <label class="crm-flabel">Lead Status</label>
          <select v-model="filters.lead_status" class="modal-select" @change="applyFilters">
            <option value="">All Lead Status</option>
            <option v-for="opt in LEAD_STATUS_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
          </select>
        </div>

        <div>
          <label class="crm-flabel">Lead Stage</label>
          <select v-model="filters.lead_stage" class="modal-select" @change="applyFilters">
            <option value="">All Lead Stages</option>
            <option v-for="opt in LEAD_STAGE_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
          </select>
        </div>

        <div>
          <label class="crm-flabel">Lead Intent</label>
          <select v-model="filters.lead_intent" class="modal-select" @change="applyFilters">
            <option value="">All Intents</option>
            <option v-for="opt in LEAD_INTENT_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
          </select>
        </div>

        <div>
          <label class="crm-flabel">Activity</label>
          <select v-model="filters.activity" class="modal-select" @change="applyFilters">
            <option value="">All Activities</option>
            <option v-for="opt in ACTIVITY_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
          </select>
        </div>

        <div>
          <label class="crm-flabel">Follow-up From (IST)</label>
          <input v-model="filters.date_from" type="datetime-local" class="modal-input" @change="applyFilters" />
        </div>

        <div>
          <label class="crm-flabel">Follow-up To (IST)</label>
          <input v-model="filters.date_to" type="datetime-local" class="modal-input" @change="applyFilters" />
        </div>
      </div>
    </div>

    <!-- Section Header -->
    <div class="crm-list-header">
      <div>
        <h3 style="font-size: 1.05rem; margin: 0;">
          {{ bucketHeading }} ({{ total.toLocaleString() }})
        </h3>
      </div>
      <div style="display: flex; gap: 8px; align-items: center;">
        <button type="button" class="icon-btn" :class="{ active: activeBucket === 'closed' }" @click="selectBucket('closed')">
          Closed ({{ counts.closed }})
        </button>
        <button type="button" class="icon-btn" @click="fetchLeads" :disabled="loading">
          🔄 Refresh
        </button>
      </div>
    </div>

    <!-- Loading / Empty / Leads Cards -->
    <div v-if="loading" class="glass-panel" style="padding: 40px; text-align: center; color: #64748b;">
      Loading CRM calling list...
    </div>

    <div v-else-if="leads.length === 0" class="glass-panel" style="padding: 40px; text-align: center; color: #64748b;">
      <div style="font-size: 2rem; margin-bottom: 8px;">{{ activeBucket === 'overdue' ? '🎉' : '📭' }}</div>
      <strong style="color: #0f172a; font-size: 1rem;">
        {{ activeBucket === 'overdue' ? 'No Overdue Tasks!' : 'No Leads in This View' }}
      </strong>
      <p style="font-size: 0.86rem; margin-top: 4px;">
        {{ activeBucket === 'overdue'
          ? 'All scheduled follow-ups are up to date.'
          : 'Search a vehicle or mobile number to automatically add leads here for calling.' }}
      </p>
    </div>

    <div v-else class="crm-leads-grid">
      <div
        v-for="lead in leads"
        :key="lead.id"
        class="crm-lead-card"
        :class="{
          'card-overdue': lead.is_overdue,
          'card-due-today': !lead.is_overdue && lead.is_due_today,
          'card-closed': lead.is_closed
        }"
      >
        <!-- Top Row: Owner + Reg No + Overdue/Today Badge -->
        <div class="lead-card-top">
          <div>
            <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
              <span class="reg-no-badge">{{ lead.reg_no }}</span>
              <span v-if="lead.is_overdue" class="overdue-chip">
                ⚠️ {{ formatOverdueDuration(lead.overdue_minutes) }}
              </span>
              <span v-else-if="lead.is_due_today" class="today-chip">
                📅 Due Today
              </span>
              <span v-else-if="lead.is_uncalled" class="uncalled-chip">
                🆕 New Lead
              </span>
              <span v-if="isAdminView" class="rm-owner-chip">
                👤 {{ lead.rm_name }}
              </span>
            </div>
            <div class="lead-owner-name">{{ lead.name || 'Unknown Owner' }}</div>
            <div class="lead-vehicle-sub" v-if="lead.make || lead.model_variant">
              {{ lead.make ? lead.make + ' ' : '' }}{{ lead.model_variant }}
            </div>
          </div>
        </div>

        <!-- Contact & Address -->
        <div class="lead-contact-box">
          <div><strong>📱 Mobile:</strong> {{ lead.mobile || 'N/A' }}</div>
          <div v-if="lead.address" class="lead-addr"><strong>📍 Address:</strong> {{ lead.address }}</div>
        </div>

        <!-- Follow-up Date & Time -->
        <div class="lead-followup-row" v-if="lead.followup_at">
          <span>
            <strong>⏰ Follow-up:</strong>
            <span :style="{ color: lead.is_overdue ? '#b91c1c' : '#1d4ed8', fontWeight: '700', marginLeft: '4px' }">
              {{ formatIstDateTime(lead.followup_at) }}
            </span>
          </span>
        </div>

        <!-- Status Pills -->
        <div class="lead-pills-row">
          <span v-if="lead.call_status" class="crm-pill" :style="getPillStyle(lead.call_status)">
            {{ lead.call_status }}
          </span>
          <span v-if="lead.lead_status" class="crm-pill" :style="getPillStyle(lead.lead_status)">
            {{ lead.lead_status }}
          </span>
          <span v-if="lead.lead_stage" class="crm-pill" :style="getPillStyle(lead.lead_stage)">
            {{ lead.lead_stage }}
          </span>
          <span v-if="lead.lead_intent" class="crm-pill" :style="getPillStyle(lead.lead_intent)">
            {{ lead.lead_intent }}
          </span>
          <span v-if="lead.activity" class="crm-pill" :style="getPillStyle(lead.activity)">
            {{ lead.activity }}
          </span>
          <span
            v-if="!lead.call_status && !lead.lead_status && !lead.lead_stage && !lead.lead_intent && !lead.activity"
            style="font-size: 0.76rem; color: #94a3b8;"
          >
            No call status updated yet
          </span>
        </div>

        <!-- Latest Call Remarks -->
        <div v-if="lead.latest_remarks" class="lead-remarks-box">
          <strong>💬 Remarks:</strong> {{ lead.latest_remarks }}
        </div>

        <!-- Action Buttons -->
        <div class="lead-actions-row">
          <a
            v-if="lead.mobile"
            :href="`tel:${lead.mobile}`"
            class="lead-call-btn"
          >
            📞 Call {{ lead.mobile }}
          </a>
          <button
            type="button"
            class="lead-update-btn"
            @click="openUpdateModal(lead)"
          >
            ✏️ Update Call / Task
          </button>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div v-if="totalPages > 1" class="crm-pagination">
      <button class="icon-btn" :disabled="page <= 1 || loading" @click="goToPage(page - 1)">
        ← Previous
      </button>
      <span style="font-size: 0.86rem; font-weight: 600; color: #475569;">
        Page {{ page }} of {{ totalPages }}
      </span>
      <button class="icon-btn" :disabled="page >= totalPages || loading" @click="goToPage(page + 1)">
        Next →
      </button>
    </div>

    <!-- Call Update & Timeline Modal -->
    <LeadUpdateModal
      v-if="editingLead"
      :lead="editingLead"
      :token="token"
      :api-base="apiBase"
      @close="editingLead = null"
      @saved="onLeadSaved"
      @show-toast="(m, t) => $emit('show-toast', m, t)"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import LeadUpdateModal from './LeadUpdateModal.vue'
import {
  CALL_STATUS_OPTIONS,
  LEAD_STATUS_OPTIONS,
  LEAD_STAGE_OPTIONS,
  LEAD_INTENT_OPTIONS,
  ACTIVITY_OPTIONS,
  getPillStyle,
  formatIstDateTime,
  formatOverdueDuration,
} from '../utils/crmStyles'

const props = defineProps({
  token: { type: String, required: true },
  apiBase: { type: String, default: '' },
  isAdminView: { type: Boolean, default: false },
  usersList: { type: Array, default: () => [] },
  initialBucket: { type: String, default: 'all' },
})

const emit = defineEmits(['logout', 'show-toast', 'counts-updated'])

const activeBucket = ref(props.initialBucket || 'all')
const showAdvancedFilters = ref(props.isAdminView)
const loading = ref(false)
const leads = ref([])
const total = ref(0)
const page = ref(1)
const limit = ref(50)
const totalPages = ref(1)
const counts = ref({ all: 0, overdue: 0, daily: 0, uncalled: 0, closed: 0 })
const editingLead = ref(null)

const filters = ref({
  query: '',
  user_id: '',
  call_status: '',
  lead_status: '',
  lead_stage: '',
  lead_intent: '',
  activity: '',
  date_from: '',
  date_to: '',
})

watch(
  () => props.initialBucket,
  (val) => {
    if (val && val !== activeBucket.value) {
      activeBucket.value = val
      page.value = 1
      fetchLeads()
    }
  }
)

const activeFilterCount = computed(() => {
  const f = filters.value
  return [
    f.user_id,
    f.call_status,
    f.lead_status,
    f.lead_stage,
    f.lead_intent,
    f.activity,
    f.date_from,
    f.date_to,
  ].filter(Boolean).length
})

const bucketHeading = computed(() => {
  const labels = {
    overdue: '⚠️ Overdue Follow-ups',
    daily: '📅 Daily Tasks (Today)',
    uncalled: '🆕 Pending First Call',
    closed: '✅ Closed / Disqualified Leads',
    all: '📞 All CRM Calling Leads',
  }
  return labels[activeBucket.value] || 'CRM Calling Leads'
})

const fetchLeads = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.append('task_bucket', activeBucket.value)
    params.append('page', page.value)
    params.append('limit', limit.value)

    if (props.isAdminView && filters.value.user_id) params.append('user_id', filters.value.user_id)
    if (filters.value.query.trim()) params.append('query', filters.value.query.trim())
    if (filters.value.call_status) params.append('call_status', filters.value.call_status)
    if (filters.value.lead_status) params.append('lead_status', filters.value.lead_status)
    if (filters.value.lead_stage) params.append('lead_stage', filters.value.lead_stage)
    if (filters.value.lead_intent) params.append('lead_intent', filters.value.lead_intent)
    if (filters.value.activity) params.append('activity', filters.value.activity)
    if (filters.value.date_from) params.append('date_from', filters.value.date_from)
    if (filters.value.date_to) params.append('date_to', filters.value.date_to)

    const res = await fetch(`${props.apiBase}/api/crm/leads?${params.toString()}`, {
      headers: { Authorization: `Bearer ${props.token}` },
    })
    if (res.status === 401 || res.status === 403) {
      emit('logout')
      return
    }
    const data = await res.json()
    leads.value = data.data || []
    total.value = data.total || 0
    totalPages.value = data.total_pages || 1
    if (data.counts) {
      counts.value = data.counts
      emit('counts-updated', data.counts)
    }
  } catch (err) {
    console.error('Failed to load CRM leads:', err)
  } finally {
    loading.value = false
  }
}

const selectBucket = (bucket) => {
  activeBucket.value = bucket
  page.value = 1
  fetchLeads()
}

const applyFilters = () => {
  page.value = 1
  fetchLeads()
}

const resetFilters = () => {
  filters.value = {
    query: '',
    user_id: '',
    call_status: '',
    lead_status: '',
    lead_stage: '',
    lead_intent: '',
    activity: '',
    date_from: '',
    date_to: '',
  }
  page.value = 1
  fetchLeads()
}

const goToPage = (p) => {
  page.value = p
  fetchLeads()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

const openUpdateModal = (lead) => {
  editingLead.value = lead
}

const onLeadSaved = () => {
  editingLead.value = null
  fetchLeads()
}

onMounted(fetchLeads)

defineExpose({ fetchLeads, selectBucket })
</script>

<style scoped>
.task-buckets-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 14px;
}

@media (max-width: 900px) {
  .task-buckets-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.bucket-card {
  text-align: left;
  padding: 14px 16px;
  border-radius: 12px;
  background: #ffffff;
  border: 2px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: all 0.15s ease;
}

.bucket-card:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
}

.bucket-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.bucket-title {
  font-size: 0.86rem;
  font-weight: 700;
  color: #0f172a;
}

.bucket-count {
  font-size: 1.25rem;
  font-weight: 800;
  color: #0f172a;
}

.bucket-sub {
  font-size: 0.74rem;
  color: #64748b;
}

.bucket-card.overdue.active {
  border-color: #dc2626;
  background: #fef2f2;
}
.bucket-card.overdue .bucket-count {
  color: #dc2626;
}

.bucket-card.daily.active {
  border-color: #2563eb;
  background: #eff6ff;
}
.bucket-card.daily .bucket-count {
  color: #2563eb;
}

.bucket-card.uncalled.active {
  border-color: #d97706;
  background: #fffbeb;
}
.bucket-card.uncalled .bucket-count {
  color: #d97706;
}

.bucket-card.all.active {
  border-color: #0f172a;
  background: #f8fafc;
}

.overdue-alert-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 11px 16px;
  margin-bottom: 14px;
  background: #fee2e2;
  border: 1.5px solid #fca5a5;
  color: #991b1b;
  border-radius: 10px;
  cursor: pointer;
  font-size: 0.88rem;
}

.overdue-banner-cta {
  font-weight: 800;
  white-space: nowrap;
}

.crm-filters-card {
  padding: 14px;
  margin-bottom: 16px;
}

.crm-filters-top {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}

.filter-badge-count {
  background: #2563eb;
  color: #ffffff;
  font-size: 0.7rem;
  padding: 1px 6px;
  border-radius: 999px;
  font-weight: 700;
}

.crm-adv-filters-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #e2e8f0;
}

@media (max-width: 900px) {
  .crm-adv-filters-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 520px) {
  .crm-adv-filters-grid {
    grid-template-columns: 1fr;
  }
}

.crm-flabel {
  display: block;
  font-size: 0.72rem;
  font-weight: 700;
  color: #475569;
  margin-bottom: 3px;
}

.crm-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  flex-wrap: wrap;
  gap: 8px;
}

.crm-leads-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
}

@media (max-width: 860px) {
  .crm-leads-grid {
    grid-template-columns: 1fr;
  }
}

.crm-lead-card {
  background: #ffffff;
  border: 1.5px solid #e2e8f0;
  border-radius: 12px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}

.crm-lead-card.card-overdue {
  border-color: #ef4444;
  background: linear-gradient(to bottom, #fef2f2 0%, #ffffff 35%);
}

.crm-lead-card.card-due-today {
  border-color: #3b82f6;
}

.crm-lead-card.card-closed {
  opacity: 0.85;
}

.reg-no-badge {
  background: #fef08a;
  color: #0f172a;
  border: 1.5px solid #eab308;
  font-family: monospace;
  font-weight: 800;
  font-size: 0.88rem;
  padding: 2px 8px;
  border-radius: 6px;
}

.overdue-chip {
  font-size: 0.72rem;
  font-weight: 800;
  color: #ffffff;
  background: #dc2626;
  padding: 2px 8px;
  border-radius: 999px;
}

.today-chip {
  font-size: 0.72rem;
  font-weight: 800;
  color: #1d4ed8;
  background: #dbeafe;
  padding: 2px 8px;
  border-radius: 999px;
}

.uncalled-chip {
  font-size: 0.72rem;
  font-weight: 800;
  color: #92400e;
  background: #fef3c7;
  padding: 2px 8px;
  border-radius: 999px;
}

.rm-owner-chip {
  font-size: 0.72rem;
  font-weight: 700;
  color: #334155;
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 999px;
}

.lead-owner-name {
  font-size: 1.02rem;
  font-weight: 700;
  color: #0f172a;
  margin-top: 6px;
}

.lead-vehicle-sub {
  font-size: 0.8rem;
  color: #64748b;
  font-weight: 500;
}

.lead-contact-box {
  font-size: 0.82rem;
  color: #334155;
  background: #f8fafc;
  border-radius: 8px;
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.lead-addr {
  color: #475569;
  line-height: 1.35;
}

.lead-followup-row {
  font-size: 0.82rem;
  color: #334155;
}

.lead-pills-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.crm-pill {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 3px 9px;
  border-radius: 999px;
}

.lead-remarks-box {
  font-size: 0.8rem;
  color: #1e293b;
  background: #f8fafc;
  border-left: 3px solid #94a3b8;
  padding: 6px 10px;
  border-radius: 4px;
}

.lead-actions-row {
  display: flex;
  gap: 8px;
  margin-top: auto;
  padding-top: 4px;
}

.lead-call-btn {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: #059669;
  color: #ffffff;
  font-size: 0.84rem;
  font-weight: 700;
  padding: 9px 12px;
  border-radius: 8px;
  text-decoration: none;
}

.lead-call-btn:hover {
  background: #047857;
}

.lead-update-btn {
  flex: 1;
  background: #2563eb;
  color: #ffffff;
  font-size: 0.84rem;
  font-weight: 700;
  padding: 9px 12px;
  border-radius: 8px;
}

.lead-update-btn:hover {
  background: #1d4ed8;
}

.crm-pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 14px;
  margin-top: 18px;
}
</style>
