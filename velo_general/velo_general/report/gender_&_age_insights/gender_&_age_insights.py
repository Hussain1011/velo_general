# Copyright (c) 2025, Hussain and contributors
# For license information, please see license.txt

# import frappe

import frappe
from frappe.utils import getdate, nowdate

# ===== CONFIG =====
# age buckets are [start, end) except the last which is open-ended
AGE_BUCKETS = [(15, 20), (20, 25), (25, 30), (30, 35), (35, 40),
               (40, 45), (45, 50), (50, 55), (55, 60), (60, 200)]
GENDER_LABELS = ["Male", "Female", "Other/Unknown"]

def execute(filters=None):
    filters = filters or {}

    gender_filter = (filters.get("gender") or "").strip()  # "Male" | "Female" | "" (all)
    chart_mode    = (filters.get("chart_mode") or "Age Buckets").strip()  # "Age Buckets" | "Gender Share"

    # ---- Fetch distinct users who have at least one Booked booking ----
    # Your schema: bookings.user_id -> users.id
    params = {}
    gender_clause = ""
    if gender_filter:
        gender_clause = "AND COALESCE(u.gender, '') = %(g)s"
        params["g"] = gender_filter

    rows = frappe.db.sql("""
        SELECT DISTINCT
               u.id      AS user_id,
               COALESCE(NULLIF(u.gender, ''), 'Other/Unknown') AS gender,
               u.dob     AS dob
        FROM `tabBookings` b
        INNER JOIN `tabVelo Users` u ON u.name = b.velo_user
        WHERE COALESCE(b.status, '') = 'Booked'
          {gender_clause}
    """.format(gender_clause=gender_clause), params, as_dict=True)

    # ---- Prepare counters ----
    total_users = len(rows)
    gender_counts = {g: 0 for g in GENDER_LABELS}
    # bucket label helper
    def bucket_label(lo, hi):
        return f"Age {lo}-{hi}" if hi < 200 else f"Age {lo}+"

    bucket_labels = [bucket_label(lo, hi) for lo, hi in AGE_BUCKETS]
    # counts per bucket per gender
    age_bucket_counts = {g: {lbl: 0 for lbl in bucket_labels} for g in GENDER_LABELS}

    # ---- Helpers ----
    def age_years(dob):
        if not dob:
            return None
        today = getdate(nowdate())
        dob_d = getdate(dob)
        # integer age
        age = today.year - dob_d.year - ((today.month, today.day) < (dob_d.month, dob_d.day))
        return max(0, age)

    def normalize_gender(g):
        g = (g or "").strip().title()
        if g in ("Male", "Female"):
            return g
        return "Other/Unknown"

    def age_to_bucket(age):
        if age is None:
            return None
        for lo, hi in AGE_BUCKETS:
            if lo <= age < hi:
                return bucket_label(lo, hi)
        return bucket_label(AGE_BUCKETS[-1][0], AGE_BUCKETS[-1][1])

    # ---- Aggregate ----
    for r in rows:
        g = normalize_gender(r.gender)
        gender_counts[g] += 1

        a = age_years(r.dob)
        b = age_to_bucket(a)
        if b:
            age_bucket_counts[g][b] += 1

    # ---- Gender percentages ----
    def pct(n, d):
        return round((n / d * 100.0), 2) if d else 0.0

    gender_pct = {g: pct(c, total_users) for g, c in gender_counts.items()}

    # ---- Table section (compact) ----
    columns = [
        {"label": "Metric", "fieldname": "metric", "fieldtype": "Data", "width": 220},
        {"label": "Male", "fieldname": "male", "fieldtype": "Data", "width": 120},
        {"label": "Female", "fieldname": "female", "fieldtype": "Data", "width": 120},
        {"label": "Other/Unknown", "fieldname": "other", "fieldtype": "Data", "width": 150},
        {"label": "Total", "fieldname": "total", "fieldtype": "Data", "width": 100},
    ]

    table = []
    table.append({
        "metric": "User Count (Booked)",
        "male": gender_counts["Male"],
        "female": gender_counts["Female"],
        "other": gender_counts["Other/Unknown"],
        "total": total_users,
    })
    table.append({
        "metric": "Gender Share (%)",
        "male": f"{gender_pct['Male']}%",
        "female": f"{gender_pct['Female']}%",
        "other": f"{gender_pct['Other/Unknown']}%",
        "total": "100%" if total_users else "0%",
    })

    # ---- Chart data ----
    if chart_mode == "Gender Share":
        # Donut of gender percentages
        chart = {
            "data": {
                "labels": GENDER_LABELS,
                "datasets": [{
                    "name": "Gender %",
                    "values": [gender_pct[g] for g in GENDER_LABELS],
                }],
            },
            "type": "donut",
        }
    else:
        # Grouped bar: age buckets on X, datasets per gender (counts)
        chart = {
            "data": {
                "labels": bucket_labels,
                "datasets": [
                    {"name": "Male",   "values": [age_bucket_counts["Male"][lbl]   for lbl in bucket_labels]},
                    {"name": "Female", "values": [age_bucket_counts["Female"][lbl] for lbl in bucket_labels]},
                    {"name": "Other/Unknown", "values": [age_bucket_counts["Other/Unknown"][lbl] for lbl in bucket_labels]},
                ],
            },
            "type": "bar",
            "axisOptions": {"xIsSeries": 1},
        }

    return columns, table, None, chart