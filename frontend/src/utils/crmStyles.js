export const CALL_STATUS_OPTIONS = [
  'Call Done',
  'Call Back',
  'DNP',
  'Out of Network',
  'Switch Off',
  'Wrong Number',
  'Invalid Number',
  'No incoming',
]

export const LEAD_STATUS_OPTIONS = [
  'Interested',
  'Not Interested',
  'CP',
  'Unclear Intent',
  'Plan Dropped',
]

export const LEAD_STAGE_OPTIONS = [
  'Qualified - Lead Gen',
  'Pending Qualification',
  'Future Potential',
  'Disqualified',
]

export const LEAD_INTENT_OPTIONS = ['Hot', 'Warm', 'Cold']

export const ACTIVITY_OPTIONS = [
  'Need followup',
  'SV Scheduled',
  'SV Cancelled',
  'SV Rescheduled',
  'SV Done',
  'Ghosted / Unresponsive',
]

export const MANDATORY_FOLLOWUP_STATUSES = ['Interested', 'Unclear Intent']
export const MANDATORY_FOLLOWUP_STAGES = [
  'Qualified - Lead Gen',
  'Pending Qualification',
  'Future Potential',
]

export function requiresFollowup(leadStatus, leadStage) {
  return (
    MANDATORY_FOLLOWUP_STATUSES.includes(leadStatus) ||
    MANDATORY_FOLLOWUP_STAGES.includes(leadStage)
  )
}

const BADGE_PALETTE = {
  // Call Status
  'Call Done': { bg: '#047857', color: '#ffffff' },
  'Call Back': { bg: '#dcfce7', color: '#166534' },
  'DNP': { bg: '#fee2e2', color: '#b91c1c' },
  'Out of Network': { bg: '#fef3c7', color: '#92400e' },
  'Switch Off': { bg: '#fef3c7', color: '#92400e' },
  'Wrong Number': { bg: '#b91c1c', color: '#ffffff' },
  'Invalid Number': { bg: '#b91c1c', color: '#ffffff' },
  'No incoming': { bg: '#b91c1c', color: '#ffffff' },

  // Lead Status
  'Interested': { bg: '#047857', color: '#ffffff' },
  'Not Interested': { bg: '#b91c1c', color: '#ffffff' },
  'CP': { bg: '#b91c1c', color: '#ffffff' },
  'Unclear Intent': { bg: '#fef3c7', color: '#92400e' },
  'Plan Dropped': { bg: '#b91c1c', color: '#ffffff' },

  // Lead Stage
  'Qualified - Lead Gen': { bg: '#047857', color: '#ffffff' },
  'Pending Qualification': { bg: '#fef3c7', color: '#92400e' },
  'Future Potential': { bg: '#dbeafe', color: '#1e40af' },
  'Disqualified': { bg: '#b91c1c', color: '#ffffff' },

  // Lead Intent
  'Hot': { bg: '#047857', color: '#ffffff' },
  'Warm': { bg: '#ffe4e6', color: '#be123c' },
  'Cold': { bg: '#dbeafe', color: '#1e40af' },

  // Activity
  'Need followup': { bg: '#fef3c7', color: '#92400e' },
  'SV Scheduled': { bg: '#047857', color: '#ffffff' },
  'SV Cancelled': { bg: '#b91c1c', color: '#ffffff' },
  'SV Rescheduled': { bg: '#f3e8ff', color: '#6b21a8' },
  'SV Done': { bg: '#0d9488', color: '#ffffff' },
  'Ghosted / Unresponsive': { bg: '#334155', color: '#ffffff' },
}

export function getPillStyle(value) {
  const palette = BADGE_PALETTE[value]
  if (!palette) {
    return { backgroundColor: '#f1f5f9', color: '#475569' }
  }
  return { backgroundColor: palette.bg, color: palette.color }
}

export function formatIstDateTime(isoStr) {
  if (!isoStr) return '—'
  try {
    const dt = new Date(isoStr)
    if (isNaN(dt.getTime())) return isoStr
    return dt.toLocaleString('en-IN', {
      timeZone: 'Asia/Kolkata',
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true,
    })
  } catch {
    return isoStr
  }
}

export function toIstDatetimeLocalValue(isoStr) {
  if (!isoStr) return ''
  try {
    const dt = new Date(isoStr)
    if (isNaN(dt.getTime())) return ''
    // Convert UTC Date to IST components cleanly
    const istMs = dt.getTime() + 330 * 60 * 1000
    const istDate = new Date(istMs)
    const pad = (n) => String(n).padStart(2, '0')
    return (
      `${istDate.getUTCFullYear()}-${pad(istDate.getUTCMonth() + 1)}-${pad(istDate.getUTCDate())}` +
      `T${pad(istDate.getUTCHours())}:${pad(istDate.getUTCMinutes())}`
    )
  } catch {
    return ''
  }
}

export function getQuickIstPreset(presetType) {
  const nowIstMs = Date.now() + 330 * 60 * 1000
  let targetMs = nowIstMs
  if (presetType === '2h') {
    targetMs = nowIstMs + 2 * 3600 * 1000
  } else if (presetType === 'today_5pm') {
    const d = new Date(nowIstMs)
    d.setUTCHours(17, 0, 0, 0)
    if (d.getTime() <= nowIstMs) d.setUTCDate(d.getUTCDate() + 1)
    targetMs = d.getTime()
  } else if (presetType === 'tomorrow_11am') {
    const d = new Date(nowIstMs)
    d.setUTCDate(d.getUTCDate() + 1)
    d.setUTCHours(11, 0, 0, 0)
    targetMs = d.getTime()
  } else if (presetType === '3d') {
    const d = new Date(nowIstMs)
    d.setUTCDate(d.getUTCDate() + 3)
    d.setUTCHours(11, 0, 0, 0)
    targetMs = d.getTime()
  }
  const t = new Date(targetMs)
  const pad = (n) => String(n).padStart(2, '0')
  return `${t.getUTCFullYear()}-${pad(t.getUTCMonth() + 1)}-${pad(t.getUTCDate())}T${pad(t.getUTCHours())}:${pad(t.getUTCMinutes())}`
}

export function formatOverdueDuration(minutes) {
  if (!minutes || minutes <= 0) return ''
  if (minutes < 60) return `${minutes}m overdue`
  const hours = Math.floor(minutes / 60)
  const mins = minutes % 60
  if (hours < 24) return mins > 0 ? `${hours}h ${mins}m overdue` : `${hours}h overdue`
  const days = Math.floor(hours / 24)
  const remHours = hours % 24
  return remHours > 0 ? `${days}d ${remHours}h overdue` : `${days}d overdue`
}
