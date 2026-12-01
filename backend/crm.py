import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any, Tuple

from auth import is_postgres_enabled, get_pg_connection, get_sqlite_connection

IST_OFFSET = timedelta(hours=5, minutes=30)
IST_TZ = timezone(IST_OFFSET)

CALL_STATUS_OPTIONS = [
    "Call Done",
    "Call Back",
    "DNP",
    "Out of Network",
    "Switch Off",
    "Wrong Number",
    "Invalid Number",
    "No incoming",
]

LEAD_STATUS_OPTIONS = [
    "Interested",
    "Not Interested",
    "CP",
    "Unclear Intent",
    "Plan Dropped",
]

LEAD_STAGE_OPTIONS = [
    "Qualified - Lead Gen",
    "Pending Qualification",
    "Future Potential",
    "Disqualified",
]

LEAD_INTENT_OPTIONS = [
    "Hot",
    "Warm",
    "Cold",
]

ACTIVITY_OPTIONS = [
    "Need followup",
    "SV Scheduled",
    "SV Cancelled",
    "SV Rescheduled",
    "SV Done",
    "Ghosted / Unresponsive",
]

MANDATORY_FOLLOWUP_STATUSES = {"Interested", "Unclear Intent"}
MANDATORY_FOLLOWUP_STAGES = {"Qualified - Lead Gen", "Pending Qualification", "Future Potential"}
TERMINAL_LEAD_STATUSES = {"Not Interested", "Plan Dropped", "CP"}
TERMINAL_LEAD_STAGES = {"Disqualified"}


def _now_utc_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_utc_iso(dt_val: Any) -> Optional[str]:
    if not dt_val:
        return None
    if isinstance(dt_val, str):
        s = dt_val.strip()
        if not s:
            return None
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            return s
    if isinstance(dt_val, datetime):
        if dt_val.tzinfo is not None:
            dt_val = dt_val.astimezone(timezone.utc).replace(tzinfo=None)
        return dt_val.strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(dt_val)


def _parse_dt_to_utc_naive(dt_str: Optional[str]) -> Optional[datetime]:
    """
    Parse incoming datetime strings (from <input type="datetime-local"> or ISO strings)
    to naive UTC datetime. Naive local strings (no offset/Z) are treated as IST (+05:30).
    """
    if not dt_str or not str(dt_str).strip():
        return None
    s = str(dt_str).strip()
    try:
        if s.endswith("Z"):
            dt = datetime.fromisoformat(s[:-1] + "+00:00")
            return dt.astimezone(timezone.utc).replace(tzinfo=None)
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is not None:
            return dt.astimezone(timezone.utc).replace(tzinfo=None)
        # Naive string from browser datetime-local input -> interpret as IST (+05:30)
        return (dt.replace(tzinfo=IST_TZ)).astimezone(timezone.utc).replace(tzinfo=None)
    except Exception:
        return None


def _parse_ist_date_bound(date_str: Optional[str], end_of_day: bool = False) -> Optional[datetime]:
    if not date_str or not str(date_str).strip():
        return None
    s = str(date_str).strip()
    try:
        if len(s) == 10:
            d = datetime.strptime(s, "%Y-%m-%d")
            if end_of_day:
                d = d.replace(hour=23, minute=59, second=59, microsecond=999999)
            else:
                d = d.replace(hour=0, minute=0, second=0, microsecond=0)
            return d.replace(tzinfo=IST_TZ).astimezone(timezone.utc).replace(tzinfo=None)
        return _parse_dt_to_utc_naive(s)
    except Exception:
        return None


def _display_name(email: Optional[str], full_name: Optional[str]) -> str:
    if full_name and str(full_name).strip():
        return str(full_name).strip()
    if email:
        return email.split("@")[0]
    return "Unknown RM"


def init_crm_db():
    """Initialize CRM tables (search_history, crm_leads, lead_activity_logs) in Postgres or SQLite."""
    if is_postgres_enabled():
        try:
            conn = get_pg_connection()
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS search_history (
                        id SERIAL PRIMARY KEY,
                        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        raw_query TEXT NOT NULL,
                        normalized_query VARCHAR(128) NOT NULL,
                        search_type VARCHAR(32) NOT NULL DEFAULT 'reg_no',
                        found BOOLEAN NOT NULL DEFAULT FALSE,
                        matched_count INTEGER NOT NULL DEFAULT 0,
                        matched_reg_no VARCHAR(64) DEFAULT '',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                cur.execute("CREATE INDEX IF NOT EXISTS idx_sh_user_id ON search_history(user_id);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_sh_norm_q ON search_history(normalized_query);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_sh_created_at ON search_history(created_at DESC);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_sh_found ON search_history(found);")

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS crm_leads (
                        id SERIAL PRIMARY KEY,
                        assigned_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        source_record_id BIGINT,
                        reg_no VARCHAR(64) NOT NULL,
                        name TEXT DEFAULT '',
                        mobile VARCHAR(64) DEFAULT '',
                        address TEXT DEFAULT '',
                        pincode VARCHAR(32) DEFAULT '',
                        rto VARCHAR(64) DEFAULT '',
                        make VARCHAR(128) DEFAULT '',
                        model_variant VARCHAR(255) DEFAULT '',
                        call_status VARCHAR(64) DEFAULT '',
                        lead_status VARCHAR(64) DEFAULT '',
                        lead_stage VARCHAR(64) DEFAULT '',
                        lead_intent VARCHAR(32) DEFAULT '',
                        activity VARCHAR(64) DEFAULT '',
                        followup_at TIMESTAMP NULL,
                        latest_remarks TEXT DEFAULT '',
                        last_called_at TIMESTAMP NULL,
                        search_count_by_rm INTEGER NOT NULL DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(assigned_user_id, reg_no)
                    );
                """)
                cur.execute("CREATE INDEX IF NOT EXISTS idx_crm_leads_user ON crm_leads(assigned_user_id);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_crm_leads_followup ON crm_leads(assigned_user_id, followup_at);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_crm_leads_reg ON crm_leads(reg_no);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_crm_leads_status ON crm_leads(lead_status, lead_stage);")

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS lead_activity_logs (
                        id SERIAL PRIMARY KEY,
                        lead_id INTEGER NOT NULL REFERENCES crm_leads(id) ON DELETE CASCADE,
                        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                        call_status VARCHAR(64) DEFAULT '',
                        lead_status VARCHAR(64) DEFAULT '',
                        lead_stage VARCHAR(64) DEFAULT '',
                        lead_intent VARCHAR(32) DEFAULT '',
                        activity VARCHAR(64) DEFAULT '',
                        followup_at TIMESTAMP NULL,
                        remarks TEXT DEFAULT '',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                cur.execute("CREATE INDEX IF NOT EXISTS idx_lal_lead_id ON lead_activity_logs(lead_id, created_at DESC);")
            conn.commit()
            conn.close()
            print("[CRM] PostgreSQL CRM tables initialized.")
            return
        except Exception as e:
            print(f"[CRM WARNING] Postgres CRM init failed ({e}). Falling back to SQLite.")

    conn = get_sqlite_connection()
    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    raw_query TEXT NOT NULL,
                    normalized_query TEXT NOT NULL,
                    search_type TEXT NOT NULL DEFAULT 'reg_no',
                    found INTEGER NOT NULL DEFAULT 0,
                    matched_count INTEGER NOT NULL DEFAULT 0,
                    matched_reg_no TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sh_user_id ON search_history(user_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sh_norm_q ON search_history(normalized_query);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sh_created_at ON search_history(created_at DESC);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sh_found ON search_history(found);")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS crm_leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    assigned_user_id INTEGER NOT NULL,
                    source_record_id INTEGER,
                    reg_no TEXT NOT NULL,
                    name TEXT DEFAULT '',
                    mobile TEXT DEFAULT '',
                    address TEXT DEFAULT '',
                    pincode TEXT DEFAULT '',
                    rto TEXT DEFAULT '',
                    make TEXT DEFAULT '',
                    model_variant TEXT DEFAULT '',
                    call_status TEXT DEFAULT '',
                    lead_status TEXT DEFAULT '',
                    lead_stage TEXT DEFAULT '',
                    lead_intent TEXT DEFAULT '',
                    activity TEXT DEFAULT '',
                    followup_at TIMESTAMP NULL,
                    latest_remarks TEXT DEFAULT '',
                    last_called_at TIMESTAMP NULL,
                    search_count_by_rm INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(assigned_user_id, reg_no),
                    FOREIGN KEY(assigned_user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_crm_leads_user ON crm_leads(assigned_user_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_crm_leads_followup ON crm_leads(assigned_user_id, followup_at);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_crm_leads_reg ON crm_leads(reg_no);")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS lead_activity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lead_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    call_status TEXT DEFAULT '',
                    lead_status TEXT DEFAULT '',
                    lead_stage TEXT DEFAULT '',
                    lead_intent TEXT DEFAULT '',
                    activity TEXT DEFAULT '',
                    followup_at TIMESTAMP NULL,
                    remarks TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(lead_id) REFERENCES crm_leads(id) ON DELETE CASCADE,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_lal_lead_id ON lead_activity_logs(lead_id, created_at DESC);")
        print("[CRM] SQLite CRM tables initialized.")
    finally:
        conn.close()


def _detect_search_meta(raw_query: str, search_res: Dict[str, Any]) -> Tuple[str, str]:
    """Return (search_type, normalized_query) for search_history."""
    strat = search_res.get("search_strategy", "")
    data = search_res.get("data") or []
    clean_alnum = re.sub(r'[^A-Za-z0-9]', '', raw_query).upper()
    raw_digits = re.sub(r'\D', '', raw_query)
    has_letters = any(c.isalpha() for c in clean_alnum)

    if strat in ("exact_mobile", "mobile_not_found") or (not has_letters and len(raw_digits) in (10, 11, 12)):
        norm_mob = raw_digits[-10:] if len(raw_digits) >= 10 else clean_alnum
        return "mobile", norm_mob

    if data and data[0].get("reg_no"):
        return "reg_no", str(data[0]["reg_no"]).strip().upper()

    return "reg_no", clean_alnum or raw_query.strip().upper()


def _upsert_lead_pg(cur, user_id: int, rec: Dict[str, Any], now_utc: datetime) -> int:
    reg_no = str(rec.get("reg_no") or "").strip().upper()
    cur.execute("""
        INSERT INTO crm_leads (
            assigned_user_id, source_record_id, reg_no, name, mobile, address,
            pincode, rto, make, model_variant, search_count_by_rm, created_at, updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s, %s)
        ON CONFLICT (assigned_user_id, reg_no) DO UPDATE SET
            search_count_by_rm = crm_leads.search_count_by_rm + 1,
            updated_at = EXCLUDED.updated_at
        RETURNING id;
    """, (
        user_id,
        rec.get("id"),
        reg_no,
        str(rec.get("name") or ""),
        str(rec.get("mobile") or ""),
        str(rec.get("address") or ""),
        str(rec.get("pincode") or ""),
        str(rec.get("rto") or ""),
        str(rec.get("make") or ""),
        str(rec.get("model_variant") or ""),
        now_utc,
        now_utc,
    ))
    return cur.fetchone()["id"]


def _upsert_lead_sqlite(conn, user_id: int, rec: Dict[str, Any], now_str: str) -> int:
    reg_no = str(rec.get("reg_no") or "").strip().upper()
    conn.execute("""
        INSERT INTO crm_leads (
            assigned_user_id, source_record_id, reg_no, name, mobile, address,
            pincode, rto, make, model_variant, search_count_by_rm, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
        ON CONFLICT(assigned_user_id, reg_no) DO UPDATE SET
            search_count_by_rm = crm_leads.search_count_by_rm + 1,
            updated_at = excluded.updated_at;
    """, (
        user_id,
        rec.get("id"),
        reg_no,
        str(rec.get("name") or ""),
        str(rec.get("mobile") or ""),
        str(rec.get("address") or ""),
        str(rec.get("pincode") or ""),
        str(rec.get("rto") or ""),
        str(rec.get("make") or ""),
        str(rec.get("model_variant") or ""),
        now_str,
        now_str,
    ))
    row = conn.execute(
        "SELECT id FROM crm_leads WHERE assigned_user_id = ? AND reg_no = ?;",
        (user_id, reg_no)
    ).fetchone()
    return row["id"]


def record_search_and_auto_capture(
    user_id: int,
    raw_query: str,
    search_res: Dict[str, Any],
    auto_add: bool = True,
    max_auto_add: int = 5
) -> Dict[str, Any]:
    """
    Logs an RM search into search_history and automatically adds matched vehicle leads
    into crm_leads for the RM (capped at max_auto_add per single fleet-mobile search).
    Returns {auto_added_reg_nos, lead_map, global_search_count}.
    """
    strat = search_res.get("search_strategy", "")
    if strat in ("empty_prompt", "invalid_format", "invalid_reg_no_format"):
        return {"auto_added_reg_nos": [], "lead_map": {}, "global_search_count": 0}

    data = search_res.get("data") or []
    found = len(data) > 0
    matched_count = int(search_res.get("total") or len(data))
    matched_reg_no = str(data[0].get("reg_no") or "").upper() if found else ""
    search_type, normalized_query = _detect_search_meta(raw_query, search_res)
    now_utc = _now_utc_naive()
    now_str = now_utc.strftime("%Y-%m-%d %H:%M:%S")

    auto_added_reg_nos: List[str] = []
    lead_map: Dict[str, int] = {}
    global_count = 1

    to_capture = [r for r in data[:max_auto_add] if r.get("reg_no")] if (auto_add and found) else []

    if is_postgres_enabled():
        conn = get_pg_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO search_history (
                        user_id, raw_query, normalized_query, search_type, found, matched_count, matched_reg_no, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                """, (user_id, raw_query.strip(), normalized_query, search_type, found, matched_count, matched_reg_no, now_utc))

                cur.execute(
                    "SELECT COUNT(*) AS cnt FROM search_history WHERE normalized_query = %s;",
                    (normalized_query,)
                )
                global_count = int(cur.fetchone()["cnt"])

                for rec in to_capture:
                    reg = str(rec["reg_no"]).strip().upper()
                    lid = _upsert_lead_pg(cur, user_id, rec, now_utc)
                    lead_map[reg] = lid
                    auto_added_reg_nos.append(reg)

                # Also fetch lead IDs for any remaining displayed rows already in RM's CRM
                remaining_regs = [str(r["reg_no"]).strip().upper() for r in data[max_auto_add:] if r.get("reg_no")]
                if remaining_regs:
                    cur.execute(
                        "SELECT id, reg_no FROM crm_leads WHERE assigned_user_id = %s AND reg_no = ANY(%s);",
                        (user_id, remaining_regs)
                    )
                    for row in cur.fetchall():
                        lead_map[row["reg_no"]] = row["id"]
            conn.commit()
            return {
                "auto_added_reg_nos": auto_added_reg_nos,
                "lead_map": lead_map,
                "global_search_count": global_count,
            }
        finally:
            conn.close()

    conn = get_sqlite_connection()
    try:
        with conn:
            conn.execute("""
                INSERT INTO search_history (
                    user_id, raw_query, normalized_query, search_type, found, matched_count, matched_reg_no, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (user_id, raw_query.strip(), normalized_query, search_type, 1 if found else 0, matched_count, matched_reg_no, now_str))

            global_count = int(conn.execute(
                "SELECT COUNT(*) AS cnt FROM search_history WHERE normalized_query = ?;",
                (normalized_query,)
            ).fetchone()["cnt"])

            for rec in to_capture:
                reg = str(rec["reg_no"]).strip().upper()
                lid = _upsert_lead_sqlite(conn, user_id, rec, now_str)
                lead_map[reg] = lid
                auto_added_reg_nos.append(reg)

            remaining_regs = [str(r["reg_no"]).strip().upper() for r in data[max_auto_add:] if r.get("reg_no")]
            if remaining_regs:
                placeholders = ",".join("?" for _ in remaining_regs)
                cur = conn.execute(
                    f"SELECT id, reg_no FROM crm_leads WHERE assigned_user_id = ? AND reg_no IN ({placeholders});",
                    [user_id] + remaining_regs
                )
                for row in cur.fetchall():
                    lead_map[row["reg_no"]] = row["id"]
        return {
            "auto_added_reg_nos": auto_added_reg_nos,
            "lead_map": lead_map,
            "global_search_count": global_count,
        }
    finally:
        conn.close()


def add_manual_lead(user_id: int, rec: Dict[str, Any]) -> Dict[str, Any]:
    """Explicitly add a vehicle record to an RM's CRM Calling list (e.g. from fleet mobile results)."""
    reg_no = str(rec.get("reg_no") or "").strip().upper()
    if not reg_no:
        raise ValueError("Vehicle registration number (reg_no) is required.")

    now_utc = _now_utc_naive()
    now_str = now_utc.strftime("%Y-%m-%d %H:%M:%S")

    if is_postgres_enabled():
        conn = get_pg_connection()
        try:
            with conn.cursor() as cur:
                lid = _upsert_lead_pg(cur, user_id, rec, now_utc)
            conn.commit()
            return {"status": "success", "lead_id": lid, "reg_no": reg_no}
        finally:
            conn.close()

    conn = get_sqlite_connection()
    try:
        with conn:
            lid = _upsert_lead_sqlite(conn, user_id, rec, now_str)
        return {"status": "success", "lead_id": lid, "reg_no": reg_no}
    finally:
        conn.close()


def get_search_history(
    user_id: Optional[int] = None,
    found_filter: str = "all",
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    query: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
) -> Dict[str, Any]:
    """Admin-only Flow 1: Global search history with Date, RM, and Found/Not Found filters."""
    pg = is_postgres_enabled()
    ph = "%s" if pg else "?"

    where_clauses = []
    params: List[Any] = []

    if user_id is not None:
        where_clauses.append(f"sh.user_id = {ph}")
        params.append(user_id)

    if found_filter == "found":
        where_clauses.append(f"sh.found = { 'TRUE' if pg else '1' }")
    elif found_filter == "not_found":
        where_clauses.append(f"sh.found = { 'FALSE' if pg else '0' }")

    dt_from = _parse_ist_date_bound(date_from, end_of_day=False)
    dt_to = _parse_ist_date_bound(date_to, end_of_day=True)
    if dt_from:
        where_clauses.append(f"sh.created_at >= {ph}")
        params.append(dt_from if pg else dt_from.strftime("%Y-%m-%d %H:%M:%S"))
    if dt_to:
        where_clauses.append(f"sh.created_at <= {ph}")
        params.append(dt_to if pg else dt_to.strftime("%Y-%m-%d %H:%M:%S"))

    if query and query.strip():
        q_like = f"%{query.strip().upper()}%"
        if pg:
            where_clauses.append("(UPPER(sh.normalized_query) LIKE %s OR UPPER(sh.raw_query) LIKE %s)")
        else:
            where_clauses.append("(UPPER(sh.normalized_query) LIKE ? OR UPPER(sh.raw_query) LIKE ?)")
        params.extend([q_like, q_like])

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
    offset = (page - 1) * limit

    data_sql = f"""
        SELECT
            sh.id,
            sh.user_id,
            u.email AS rm_email,
            COALESCE(u.full_name, '') AS rm_full_name,
            sh.raw_query,
            sh.normalized_query,
            sh.search_type,
            sh.found,
            sh.matched_count,
            sh.matched_reg_no,
            sh.created_at,
            COALESCE(gc.total_searches, 1) AS times_searched
        FROM search_history sh
        JOIN users u ON sh.user_id = u.id
        LEFT JOIN (
            SELECT normalized_query, COUNT(*) AS total_searches
            FROM search_history
            GROUP BY normalized_query
        ) gc ON gc.normalized_query = sh.normalized_query
        {where_sql}
        ORDER BY sh.created_at DESC, sh.id DESC
        LIMIT {ph} OFFSET {ph};
    """

    summary_sql = f"""
        SELECT
            COUNT(*) AS total_searches,
            SUM(CASE WHEN sh.found = {'TRUE' if pg else '1'} THEN 1 ELSE 0 END) AS found_count,
            SUM(CASE WHEN sh.found = {'FALSE' if pg else '0'} THEN 1 ELSE 0 END) AS not_found_count,
            COUNT(DISTINCT sh.normalized_query) AS unique_queries
        FROM search_history sh
        {where_sql};
    """

    conn = get_pg_connection() if pg else get_sqlite_connection()
    try:
        if pg:
            with conn.cursor() as cur:
                cur.execute(summary_sql, params)
                sum_row = cur.fetchone()
                cur.execute(data_sql, params + [limit, offset])
                rows = cur.fetchall()
        else:
            sum_row = conn.execute(summary_sql, params).fetchone()
            rows = conn.execute(data_sql, params + [limit, offset]).fetchall()

        total = int(sum_row["total_searches"] or 0)
        total_pages = (total + limit - 1) // limit if total > 0 else 1

        formatted = []
        for r in rows:
            formatted.append({
                "id": r["id"],
                "user_id": r["user_id"],
                "rm_email": r["rm_email"],
                "rm_name": _display_name(r["rm_email"], r["rm_full_name"]),
                "raw_query": r["raw_query"],
                "normalized_query": r["normalized_query"],
                "search_type": r["search_type"],
                "found": bool(r["found"]),
                "matched_count": int(r["matched_count"] or 0),
                "matched_reg_no": r["matched_reg_no"] or "",
                "created_at": _to_utc_iso(r["created_at"]),
                "times_searched": int(r["times_searched"] or 1),
            })

        return {
            "total": total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "summary": {
                "total_searches": total,
                "found_count": int(sum_row["found_count"] or 0),
                "not_found_count": int(sum_row["not_found_count"] or 0),
                "unique_queries": int(sum_row["unique_queries"] or 0),
            },
            "data": formatted,
        }
    finally:
        conn.close()


def _format_lead_row(r: Any, now_utc: datetime, tomorrow_start_utc: datetime) -> Dict[str, Any]:
    lead_status = r["lead_status"] or ""
    lead_stage = r["lead_stage"] or ""
    is_closed = (lead_status in TERMINAL_LEAD_STATUSES) or (lead_stage in TERMINAL_LEAD_STAGES)

    followup_iso = _to_utc_iso(r["followup_at"])
    followup_dt = _parse_dt_to_utc_naive(followup_iso) if followup_iso else None

    is_overdue = False
    is_due_today = False
    overdue_minutes = 0

    if followup_dt and not is_closed:
        if followup_dt < now_utc:
            is_overdue = True
            overdue_minutes = max(1, int((now_utc - followup_dt).total_seconds() // 60))
        elif followup_dt < tomorrow_start_utc:
            is_due_today = True

    is_uncalled = (not (r["call_status"] or "").strip()) and not is_closed

    return {
        "id": r["id"],
        "assigned_user_id": r["assigned_user_id"],
        "rm_email": r["rm_email"],
        "rm_name": _display_name(r["rm_email"], r["rm_full_name"]),
        "source_record_id": r["source_record_id"],
        "reg_no": r["reg_no"],
        "name": r["name"] or "",
        "mobile": r["mobile"] or "",
        "address": r["address"] or "",
        "pincode": r["pincode"] or "",
        "rto": r["rto"] or "",
        "make": r["make"] or "",
        "model_variant": r["model_variant"] or "",
        "call_status": r["call_status"] or "",
        "lead_status": lead_status,
        "lead_stage": lead_stage,
        "lead_intent": r["lead_intent"] or "",
        "activity": r["activity"] or "",
        "followup_at": followup_iso,
        "latest_remarks": r["latest_remarks"] or "",
        "last_called_at": _to_utc_iso(r["last_called_at"]),
        "search_count_by_rm": int(r["search_count_by_rm"] or 1),
        "created_at": _to_utc_iso(r["created_at"]),
        "updated_at": _to_utc_iso(r["updated_at"]),
        "is_closed": is_closed,
        "is_overdue": is_overdue,
        "is_due_today": is_due_today,
        "is_uncalled": is_uncalled,
        "overdue_minutes": overdue_minutes,
    }


def list_crm_leads(
    assigned_user_id: Optional[int] = None,
    task_bucket: str = "all",
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    call_status: Optional[str] = None,
    lead_status: Optional[str] = None,
    lead_stage: Optional[str] = None,
    lead_intent: Optional[str] = None,
    activity: Optional[str] = None,
    query: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
) -> Dict[str, Any]:
    """
    Flow 2: List CRM Calling leads + compute Daily Tasks & Overdue Tasks counts in IST.
    Supports filters: date & time range, RM-wise, call_status, lead_status, lead_stage, lead_intent, activity, query.
    """
    pg = is_postgres_enabled()
    ph = "%s" if pg else "?"

    now_utc = _now_utc_naive()
    now_ist = now_utc + IST_OFFSET
    tomorrow_start_ist = (now_ist.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1))
    tomorrow_start_utc = tomorrow_start_ist - IST_OFFSET

    now_val = now_utc if pg else now_utc.strftime("%Y-%m-%d %H:%M:%S")
    tom_val = tomorrow_start_utc if pg else tomorrow_start_utc.strftime("%Y-%m-%d %H:%M:%S")

    # Base scope (RM-level or Global for Admin)
    base_clauses = []
    base_params: List[Any] = []
    if assigned_user_id is not None:
        base_clauses.append(f"l.assigned_user_id = {ph}")
        base_params.append(assigned_user_id)

    base_where_sql = ("WHERE " + " AND ".join(base_clauses)) if base_clauses else ""

    not_closed_expr = (
        "COALESCE(l.lead_status, '') NOT IN ('Not Interested', 'Plan Dropped', 'CP') "
        "AND COALESCE(l.lead_stage, '') != 'Disqualified'"
    )

    counts_sql = f"""
        SELECT
            COUNT(*) AS all_count,
            SUM(CASE WHEN {not_closed_expr} AND l.followup_at IS NOT NULL AND l.followup_at < {ph} THEN 1 ELSE 0 END) AS overdue_count,
            SUM(CASE WHEN {not_closed_expr} AND l.followup_at IS NOT NULL AND l.followup_at >= {ph} AND l.followup_at < {ph} THEN 1 ELSE 0 END) AS daily_count,
            SUM(CASE WHEN {not_closed_expr} AND COALESCE(l.call_status, '') = '' THEN 1 ELSE 0 END) AS uncalled_count,
            SUM(CASE WHEN NOT ({not_closed_expr}) THEN 1 ELSE 0 END) AS closed_count
        FROM crm_leads l
        {base_where_sql};
    """
    counts_params = [now_val, now_val, tom_val] + base_params

    # Active query filters
    where_clauses = list(base_clauses)
    params: List[Any] = list(base_params)

    if task_bucket == "overdue":
        where_clauses.append(f"({not_closed_expr}) AND l.followup_at IS NOT NULL AND l.followup_at < {ph}")
        params.append(now_val)
    elif task_bucket == "daily":
        where_clauses.append(f"({not_closed_expr}) AND l.followup_at IS NOT NULL AND l.followup_at >= {ph} AND l.followup_at < {ph}")
        params.extend([now_val, tom_val])
    elif task_bucket == "uncalled":
        where_clauses.append(f"({not_closed_expr}) AND COALESCE(l.call_status, '') = ''")
    elif task_bucket == "closed":
        where_clauses.append(f"NOT ({not_closed_expr})")

    dt_from = _parse_ist_date_bound(date_from, end_of_day=False)
    dt_to = _parse_ist_date_bound(date_to, end_of_day=True)
    if dt_from:
        where_clauses.append(f"l.followup_at >= {ph}")
        params.append(dt_from if pg else dt_from.strftime("%Y-%m-%d %H:%M:%S"))
    if dt_to:
        where_clauses.append(f"l.followup_at <= {ph}")
        params.append(dt_to if pg else dt_to.strftime("%Y-%m-%d %H:%M:%S"))

    for col, val in [
        ("l.call_status", call_status),
        ("l.lead_status", lead_status),
        ("l.lead_stage", lead_stage),
        ("l.lead_intent", lead_intent),
        ("l.activity", activity),
    ]:
        if val and val.strip():
            where_clauses.append(f"{col} = {ph}")
            params.append(val.strip())

    if query and query.strip():
        q_like = f"%{query.strip().upper()}%"
        where_clauses.append(
            f"(UPPER(l.reg_no) LIKE {ph} OR UPPER(l.name) LIKE {ph} OR UPPER(l.mobile) LIKE {ph} OR UPPER(l.address) LIKE {ph})"
        )
        params.extend([q_like, q_like, q_like, q_like])

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    if task_bucket in ("overdue", "daily"):
        order_sql = "ORDER BY l.followup_at ASC, l.updated_at DESC"
    else:
        order_sql = "ORDER BY l.updated_at DESC, l.id DESC"

    offset = (page - 1) * limit
    total_sql = f"SELECT COUNT(*) AS cnt FROM crm_leads l {where_sql};"
    data_sql = f"""
        SELECT
            l.*,
            u.email AS rm_email,
            COALESCE(u.full_name, '') AS rm_full_name
        FROM crm_leads l
        JOIN users u ON l.assigned_user_id = u.id
        {where_sql}
        {order_sql}
        LIMIT {ph} OFFSET {ph};
    """

    conn = get_pg_connection() if pg else get_sqlite_connection()
    try:
        if pg:
            with conn.cursor() as cur:
                cur.execute(counts_sql, counts_params)
                cnt_row = cur.fetchone()
                cur.execute(total_sql, params)
                filtered_total = int(cur.fetchone()["cnt"] or 0)
                cur.execute(data_sql, params + [limit, offset])
                rows = cur.fetchall()
        else:
            cnt_row = conn.execute(counts_sql, counts_params).fetchone()
            filtered_total = int(conn.execute(total_sql, params).fetchone()["cnt"] or 0)
            rows = conn.execute(data_sql, params + [limit, offset]).fetchall()

        total_pages = (filtered_total + limit - 1) // limit if filtered_total > 0 else 1
        data = [_format_lead_row(r, now_utc, tomorrow_start_utc) for r in rows]

        return {
            "total": filtered_total,
            "page": page,
            "limit": limit,
            "total_pages": total_pages,
            "counts": {
                "all": int(cnt_row["all_count"] or 0),
                "overdue": int(cnt_row["overdue_count"] or 0),
                "daily": int(cnt_row["daily_count"] or 0),
                "uncalled": int(cnt_row["uncalled_count"] or 0),
                "closed": int(cnt_row["closed_count"] or 0),
            },
            "data": data,
        }
    finally:
        conn.close()


def update_crm_lead(
    lead_id: int,
    current_user: Dict[str, Any],
    call_status: str = "",
    lead_status: str = "",
    lead_stage: str = "",
    lead_intent: str = "",
    activity: str = "",
    followup_at: Optional[str] = None,
    remarks: str = "",
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Update a CRM lead after calling and append an audit row to lead_activity_logs.
    Enforces mandatory followup_at when lead_status/lead_stage requires follow-up.
    """
    c_status = (call_status or "").strip()
    l_status = (lead_status or "").strip()
    l_stage = (lead_stage or "").strip()
    l_intent = (lead_intent or "").strip()
    act = (activity or "").strip()
    rem = (remarks or "").strip()

    # Validate options if non-empty
    if c_status and c_status not in CALL_STATUS_OPTIONS:
        return False, f"Invalid Call Status: {c_status}", None
    if l_status and l_status not in LEAD_STATUS_OPTIONS:
        return False, f"Invalid Lead Status: {l_status}", None
    if l_stage and l_stage not in LEAD_STAGE_OPTIONS:
        return False, f"Invalid Lead Stage: {l_stage}", None
    if l_intent and l_intent not in LEAD_INTENT_OPTIONS:
        return False, f"Invalid Lead Intent: {l_intent}", None
    if act and act not in ACTIVITY_OPTIONS:
        return False, f"Invalid Activity: {act}", None

    parsed_followup = _parse_dt_to_utc_naive(followup_at)
    if followup_at and str(followup_at).strip() and not parsed_followup:
        return False, "Invalid Follow-up Date & Time format.", None

    # Enforce mandatory followup rule from Flow 2 specification
    requires_followup = (l_status in MANDATORY_FOLLOWUP_STATUSES) or (l_stage in MANDATORY_FOLLOWUP_STAGES)
    if requires_followup and not parsed_followup:
        return (
            False,
            "Follow-up Date & Time is mandatory when Lead Status is Interested / Unclear Intent or Lead Stage is Qualified / Pending Qualification / Future Potential.",
            None,
        )

    pg = is_postgres_enabled()
    ph = "%s" if pg else "?"
    now_utc = _now_utc_naive()
    now_ist = now_utc + IST_OFFSET
    tomorrow_start_utc = (now_ist.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)) - IST_OFFSET

    conn = get_pg_connection() if pg else get_sqlite_connection()
    try:
        if pg:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM crm_leads WHERE id = %s;", (lead_id,))
                lead = cur.fetchone()
                if not lead:
                    return False, "Lead not found.", None
                if current_user.get("role") != "admin" and lead["assigned_user_id"] != current_user["id"]:
                    return False, "You can only update your own CRM leads.", None

                cur.execute("""
                    UPDATE crm_leads
                    SET call_status = %s,
                        lead_status = %s,
                        lead_stage = %s,
                        lead_intent = %s,
                        activity = %s,
                        followup_at = %s,
                        latest_remarks = %s,
                        last_called_at = %s,
                        updated_at = %s
                    WHERE id = %s;
                """, (c_status, l_status, l_stage, l_intent, act, parsed_followup, rem, now_utc, now_utc, lead_id))

                cur.execute("""
                    INSERT INTO lead_activity_logs (
                        lead_id, user_id, call_status, lead_status, lead_stage, lead_intent, activity, followup_at, remarks, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                """, (lead_id, current_user["id"], c_status, l_status, l_stage, l_intent, act, parsed_followup, rem, now_utc))

                cur.execute("""
                    SELECT l.*, u.email AS rm_email, COALESCE(u.full_name, '') AS rm_full_name
                    FROM crm_leads l JOIN users u ON l.assigned_user_id = u.id
                    WHERE l.id = %s;
                """, (lead_id,))
                updated = cur.fetchone()
            conn.commit()
            return True, "Lead updated successfully.", _format_lead_row(updated, now_utc, tomorrow_start_utc)

        # SQLite
        lead = conn.execute("SELECT * FROM crm_leads WHERE id = ?;", (lead_id,)).fetchone()
        if not lead:
            return False, "Lead not found.", None
        if current_user.get("role") != "admin" and lead["assigned_user_id"] != current_user["id"]:
            return False, "You can only update your own CRM leads.", None

        fup_str = parsed_followup.strftime("%Y-%m-%d %H:%M:%S") if parsed_followup else None
        now_str = now_utc.strftime("%Y-%m-%d %H:%M:%S")

        with conn:
            conn.execute("""
                UPDATE crm_leads
                SET call_status = ?,
                    lead_status = ?,
                    lead_stage = ?,
                    lead_intent = ?,
                    activity = ?,
                    followup_at = ?,
                    latest_remarks = ?,
                    last_called_at = ?,
                    updated_at = ?
                WHERE id = ?;
            """, (c_status, l_status, l_stage, l_intent, act, fup_str, rem, now_str, now_str, lead_id))

            conn.execute("""
                INSERT INTO lead_activity_logs (
                    lead_id, user_id, call_status, lead_status, lead_stage, lead_intent, activity, followup_at, remarks, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (lead_id, current_user["id"], c_status, l_status, l_stage, l_intent, act, fup_str, rem, now_str))

        updated = conn.execute("""
            SELECT l.*, u.email AS rm_email, COALESCE(u.full_name, '') AS rm_full_name
            FROM crm_leads l JOIN users u ON l.assigned_user_id = u.id
            WHERE l.id = ?;
        """, (lead_id,)).fetchone()
        return True, "Lead updated successfully.", _format_lead_row(updated, now_utc, tomorrow_start_utc)
    finally:
        conn.close()


def get_lead_history(lead_id: int, current_user: Dict[str, Any]) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Fetch a lead and its full chronological call/remark activity log."""
    pg = is_postgres_enabled()
    now_utc = _now_utc_naive()
    tomorrow_start_utc = ((now_utc + IST_OFFSET).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)) - IST_OFFSET

    conn = get_pg_connection() if pg else get_sqlite_connection()
    try:
        lead_sql = """
            SELECT l.*, u.email AS rm_email, COALESCE(u.full_name, '') AS rm_full_name
            FROM crm_leads l JOIN users u ON l.assigned_user_id = u.id
            WHERE l.id = {ph};
        """.format(ph="%s" if pg else "?")

        logs_sql = """
            SELECT al.*, u.email AS actor_email, COALESCE(u.full_name, '') AS actor_full_name
            FROM lead_activity_logs al JOIN users u ON al.user_id = u.id
            WHERE al.lead_id = {ph}
            ORDER BY al.created_at DESC, al.id DESC;
        """.format(ph="%s" if pg else "?")

        if pg:
            with conn.cursor() as cur:
                cur.execute(lead_sql, (lead_id,))
                lead_row = cur.fetchone()
                if not lead_row:
                    return False, "Lead not found.", None
                if current_user.get("role") != "admin" and lead_row["assigned_user_id"] != current_user["id"]:
                    return False, "Access denied.", None
                cur.execute(logs_sql, (lead_id,))
                log_rows = cur.fetchall()
        else:
            lead_row = conn.execute(lead_sql, (lead_id,)).fetchone()
            if not lead_row:
                return False, "Lead not found.", None
            if current_user.get("role") != "admin" and lead_row["assigned_user_id"] != current_user["id"]:
                return False, "Access denied.", None
            log_rows = conn.execute(logs_sql, (lead_id,)).fetchall()

        logs = [
            {
                "id": lr["id"],
                "actor_email": lr["actor_email"],
                "actor_name": _display_name(lr["actor_email"], lr["actor_full_name"]),
                "call_status": lr["call_status"] or "",
                "lead_status": lr["lead_status"] or "",
                "lead_stage": lr["lead_stage"] or "",
                "lead_intent": lr["lead_intent"] or "",
                "activity": lr["activity"] or "",
                "followup_at": _to_utc_iso(lr["followup_at"]),
                "remarks": lr["remarks"] or "",
                "created_at": _to_utc_iso(lr["created_at"]),
            }
            for lr in log_rows
        ]
        return True, "ok", {"lead": _format_lead_row(lead_row, now_utc, tomorrow_start_utc), "logs": logs}
    finally:
        conn.close()


def get_crm_options() -> Dict[str, Any]:
    return {
        "call_statuses": CALL_STATUS_OPTIONS,
        "lead_statuses": LEAD_STATUS_OPTIONS,
        "lead_stages": LEAD_STAGE_OPTIONS,
        "lead_intents": LEAD_INTENT_OPTIONS,
        "activities": ACTIVITY_OPTIONS,
        "mandatory_followup_statuses": sorted(MANDATORY_FOLLOWUP_STATUSES),
        "mandatory_followup_stages": sorted(MANDATORY_FOLLOWUP_STAGES),
    }
