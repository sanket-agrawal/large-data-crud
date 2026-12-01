<template>
  <div class="modal-overlay" @click.self="$emit('close')">
    <div class="modal-card crm-modal-card">
      <!-- Header -->
      <div class="modal-header">
        <div>
          <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
            <span class="reg-no-badge" style="font-size: 0.9rem;">{{ lead.reg_no }}</span>
            <h3 style="margin: 0; font-size: 1.15rem;">{{ lead.name || 'Unknown Owner' }}</h3>
          </div>
          <p class="modal-subtitle" style="margin-top: 4px;">
            {{ lead.make ? lead.make + ' ' : '' }}{{ lead.model_variant || 'Vehicle Lead' }}
            <span v-if="lead.address"> • {{ lead.address }}</span>
          </p>
        </div>
        <button class="modal-close-btn" type="button" @click="$emit('close')">✕</button>
      </div>

      <!-- Direct Call Bar -->
      <div class="crm-call-strip">
        <div>
          <span style="font-size: 0.72rem; text-transform: uppercase; color: #64748b; font-weight: 700;">Lead Mobile</span>
          <div style="font-size: 1rem; font-weight: 700; color: #0f172a;">
            {{ lead.mobile || 'No mobile number' }}
          </div>
        </div>
        <div style="display: flex; gap: 8px; align-items: center;">
          <a
            v-if="lead.mobile"
            :href="`tel:${lead.mobile}`"
            class="call-btn-inline"
          >
            📞 Call Now
          </a>
          <button
            v-if="lead.mobile"
            type="button"
            class="icon-btn"
            @click="copyMobile"
          >
            📋 Copy
          </button>
        </div>
      </div>

      <div v-if="formError" class="auth-error-msg" style="margin: 0 0 12px;">
        {{ formError }}
      </div>

      <!-- Update Form -->
      <form @submit.prevent="submitUpdate" class="crm-update-form">
        <div class="crm-form-grid">
          <div class="modal-field">
            <label class="modal-label">Call Status</label>
            <select v-model="form.call_status" class="modal-select">
              <option value="">-- Select Call Status --</option>
              <option v-for="opt in CALL_STATUS_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
            </select>
          </div>

          <div class="modal-field">
            <label class="modal-label">Lead Status</label>
            <select v-model="form.lead_status" class="modal-select">
              <option value="">-- Select Lead Status --</option>
              <option v-for="opt in LEAD_STATUS_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
            </select>
          </div>

          <div class="modal-field">
            <label class="modal-label">Lead Stage</label>
            <select v-model="form.lead_stage" class="modal-select">
              <option value="">-- Select Lead Stage --</option>
              <option v-for="opt in LEAD_STAGE_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
            </select>
          </div>

          <div class="modal-field">
            <label class="modal-label">Lead Intent</label>
            <select v-model="form.lead_intent" class="modal-select">
              <option value="">-- Select Intent --</option>
              <option v-for="opt in LEAD_INTENT_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
            </select>
          </div>

          <div class="modal-field">
            <label class="modal-label">Activity</label>
            <select v-model="form.activity" class="modal-select">
              <option value="">-- Select Activity --</option>
              <option v-for="opt in ACTIVITY_OPTIONS" :key="opt" :value="opt">{{ opt }}</option>
            </select>
          </div>

          <div class="modal-field">
            <label class="modal-label" style="display: flex; justify-content: space-between; align-items: center;">
              <span>Follow-up Date & Time (IST)</span>
              <span v-if="followupMandatory" class="mandatory-badge">Required *</span>
            </label>
            <input
              v-model="form.followup_at"
              type="datetime-local"
              class="modal-input"
              :class="{ 'input-mandatory-missing': followupMandatory && !form.followup_at }"
            />
            <div class="preset-chips">
              <button type="button" class="preset-chip" @click="applyPreset('2h')">+2 Hrs</button>
              <button type="button" class="preset-chip" @click="applyPreset('today_5pm')">Today 5 PM</button>
              <button type="button" class="preset-chip" @click="applyPreset('tomorrow_11am')">Tmrw 11 AM</button>
              <button type="button" class="preset-chip" @click="applyPreset('3d')">+3 Days</button>
              <button v-if="form.followup_at" type="button" class="preset-chip clear" @click="form.followup_at = ''">Clear</button>
            </div>
          </div>
        </div>

        <!-- Live Preview Pills -->
        <div class="crm-pills-preview" v-if="hasAnyStatus">
          <span v-if="form.call_status" class="crm-pill" :style="getPillStyle(form.call_status)">{{ form.call_status }}</span>
          <span v-if="form.lead_status" class="crm-pill" :style="getPillStyle(form.lead_status)">{{ form.lead_status }}</span>
          <span v-if="form.lead_stage" class="crm-pill" :style="getPillStyle(form.lead_stage)">{{ form.lead_stage }}</span>
          <span v-if="form.lead_intent" class="crm-pill" :style="getPillStyle(form.lead_intent)">{{ form.lead_intent }}</span>
          <span v-if="form.activity" class="crm-pill" :style="getPillStyle(form.activity)">{{ form.activity }}</span>
        </div>

        <div class="modal-field" style="margin-top: 10px;">
          <label class="modal-label">Call Remarks</label>
          <textarea
            v-model="form.remarks"
            class="modal-input"
            rows="3"
            placeholder="Type details of conversation here and record it..."
            style="resize: vertical;"
          ></textarea>
        </div>

        <div v-if="followupMandatory" class="followup-rule-hint">
          Follow-up Date & Time is mandatory for <strong>Interested</strong>, <strong>Unclear Intent</strong>, <strong>Qualified</strong>, <strong>Pending Qualification</strong>, and <strong>Future Potential</strong> leads.
        </div>

        <div class="modal-footer" style="margin-top: 14px;">
          <button type="button" class="modal-btn-cancel" @click="$emit('close')">Cancel</button>
          <button type="submit" class="modal-btn-submit" :disabled="saving">
            {{ saving ? 'Saving Call Update...' : 'Save Call Update' }}
          </button>
        </div>
      </form>

      <!-- Previous Call Logs Timeline -->
      <div class="crm-history-section">
        <div class="crm-history-title">
          Previous Call & Activity Log ({{ historyLogs.length }})
        </div>
        <div v-if="historyLoading" style="font-size: 0.85rem; color: #64748b; padding: 10px 0;">
          Loading activity log...
        </div>
        <div v-else-if="historyLogs.length === 0" style="font-size: 0.85rem; color: #94a3b8; padding: 8px 0;">
          No call updates recorded yet for this lead.
        </div>
        <div v-else class="crm-history-list">
          <div v-for="log in historyLogs" :key="log.id" class="crm-history-item">
            <div class="crm-history-meta">
              <span style="font-weight: 700; color: #0f172a;">{{ log.actor_name }}</span>
              <span style="color: #64748b;">{{ formatIstDateTime(log.created_at) }}</span>
            </div>
            <div class="crm-history-pills">
              <span v-if="log.call_status" class="crm-pill-sm" :style="getPillStyle(log.call_status)">{{ log.call_status }}</span>
              <span v-if="log.lead_status" class="crm-pill-sm" :style="getPillStyle(log.lead_status)">{{ log.lead_status }}</span>
              <span v-if="log.lead_stage" class="crm-pill-sm" :style="getPillStyle(log.lead_stage)">{{ log.lead_stage }}</span>
              <span v-if="log.lead_intent" class="crm-pill-sm" :style="getPillStyle(log.lead_intent)">{{ log.lead_intent }}</span>
              <span v-if="log.activity" class="crm-pill-sm" :style="getPillStyle(log.activity)">{{ log.activity }}</span>
              <span v-if="log.followup_at" class="crm-pill-sm" style="background: #eff6ff; color: #1d4ed8;">
                📅 Follow-up: {{ formatIstDateTime(log.followup_at) }}
              </span>
            </div>
            <div v-if="log.remarks" class="crm-history-remark">
              "{{ log.remarks }}"
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  CALL_STATUS_OPTIONS,
  LEAD_STATUS_OPTIONS,
  LEAD_STAGE_OPTIONS,
  LEAD_INTENT_OPTIONS,
  ACTIVITY_OPTIONS,
  requiresFollowup,
  getPillStyle,
  formatIstDateTime,
  toIstDatetimeLocalValue,
  getQuickIstPreset,
} from '../utils/crmStyles'

const props = defineProps({
  lead: { type: Object, required: true },
  token: { type: String, required: true },
  apiBase: { type: String, default: '' },
})

const emit = defineEmits(['close', 'saved', 'show-toast'])

const form = ref({
  call_status: props.lead.call_status || '',
  lead_status: props.lead.lead_status || '',
  lead_stage: props.lead.lead_stage || '',
  lead_intent: props.lead.lead_intent || '',
  activity: props.lead.activity || '',
  followup_at: toIstDatetimeLocalValue(props.lead.followup_at),
  remarks: '',
})

const saving = ref(false)
const formError = ref('')
const historyLogs = ref([])
const historyLoading = ref(false)

const followupMandatory = computed(() =>
  requiresFollowup(form.value.lead_status, form.value.lead_stage)
)

const hasAnyStatus = computed(() =>
  Boolean(
    form.value.call_status ||
    form.value.lead_status ||
    form.value.lead_stage ||
    form.value.lead_intent ||
    form.value.activity
  )
)

const applyPreset = (preset) => {
  form.value.followup_at = getQuickIstPreset(preset)
}

const copyMobile = () => {
  if (!props.lead.mobile) return
  navigator.clipboard.writeText(props.lead.mobile)
  emit('show-toast', `Copied ${props.lead.mobile}`, 'success')
}

const fetchHistory = async () => {
  historyLoading.value = true
  try {
    const res = await fetch(`${props.apiBase}/api/crm/leads/${props.lead.id}/history`, {
      headers: { Authorization: `Bearer ${props.token}` },
    })
    if (res.ok) {
      const data = await res.json()
      historyLogs.value = data.logs || []
    }
  } catch (err) {
    console.error('Failed to fetch lead history', err)
  } finally {
    historyLoading.value = false
  }
}

const submitUpdate = async () => {
  formError.value = ''
  if (followupMandatory.value && !form.value.followup_at) {
    formError.value =
      'Please choose a Follow-up Date & Time (required for Interested, Unclear Intent, Qualified, Pending Qualification, or Future Potential leads).'
    return
  }

  saving.value = true
  try {
    const res = await fetch(`${props.apiBase}/api/crm/leads/${props.lead.id}`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${props.token}`,
      },
      body: JSON.stringify({
        call_status: form.value.call_status,
        lead_status: form.value.lead_status,
        lead_stage: form.value.lead_stage,
        lead_intent: form.value.lead_intent,
        activity: form.value.activity,
        followup_at: form.value.followup_at || null,
        remarks: form.value.remarks || props.lead.latest_remarks || '',
      }),
    })
    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.detail || 'Failed to update lead')
    }
    emit('show-toast', `Updated call status for ${props.lead.reg_no}`, 'success')
    emit('saved', data.lead)
  } catch (err) {
    formError.value = err.message
  } finally {
    saving.value = false
  }
}

onMounted(fetchHistory)
</script>

<style scoped>
.crm-modal-card {
  max-width: 680px;
  width: 95%;
  max-height: 90vh;
  overflow-y: auto;
}

.crm-call-strip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}

.call-btn-inline {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: #059669;
  color: #ffffff;
  font-weight: 700;
  font-size: 0.85rem;
  padding: 8px 14px;
  border-radius: 8px;
  text-decoration: none;
}

.call-btn-inline:hover {
  background: #047857;
}

.crm-form-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

@media (max-width: 600px) {
  .crm-form-grid {
    grid-template-columns: 1fr;
  }
}

.mandatory-badge {
  font-size: 0.72rem;
  font-weight: 700;
  color: #b91c1c;
  background: #fee2e2;
  padding: 2px 7px;
  border-radius: 999px;
}

.input-mandatory-missing {
  border-color: #dc2626 !important;
  background: #fef2f2 !important;
}

.preset-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}

.preset-chip {
  font-size: 0.72rem;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: 6px;
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #bfdbfe;
}

.preset-chip:hover {
  background: #dbeafe;
}

.preset-chip.clear {
  background: #f1f5f9;
  color: #64748b;
  border-color: #cbd5e1;
}

.crm-pills-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.crm-pill {
  display: inline-block;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 3px 10px;
  border-radius: 999px;
}

.followup-rule-hint {
  margin-top: 8px;
  font-size: 0.78rem;
  color: #92400e;
  background: #fef3c7;
  border: 1px solid #fde68a;
  border-radius: 8px;
  padding: 8px 10px;
}

.crm-history-section {
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid #e2e8f0;
}

.crm-history-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #334155;
  margin-bottom: 10px;
}

.crm-history-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 220px;
  overflow-y: auto;
}

.crm-history-item {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 10px 12px;
}

.crm-history-meta {
  display: flex;
  justify-content: space-between;
  font-size: 0.76rem;
  margin-bottom: 6px;
}

.crm-history-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.crm-pill-sm {
  font-size: 0.7rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
}

.crm-history-remark {
  margin-top: 6px;
  font-size: 0.82rem;
  color: #1e293b;
  font-style: italic;
}

.reg-no-badge {
  background: #fef08a;
  color: #0f172a;
  border: 1.5px solid #eab308;
  font-family: monospace;
  font-weight: 800;
  padding: 3px 9px;
  border-radius: 6px;
  letter-spacing: 0.04em;
}
</style>
