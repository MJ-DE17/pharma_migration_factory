# """DE-058 Pharma Historical Data Migration Factory - Operations & Approval App (Streamlit).

# Visual Palette (Pharma Ocean-Teal):
#   #1A4D6D (Deep Navy)  - primary headers, hero banner, high-severity bars, primary text
#   #2A7A9D (Steel Teal) - primary actions/buttons, active states, main chart series
#   #4A9BBE (Cerulean)   - secondary highlights, medium-risk tiers, accent stripes
#   #7FB3C1 (Muted Sky)  - borders, dividers, normal/baseline series, subtle accents
#   #B3D7E0 (Ice Mist)   - soft card tints, callout surfaces, subtle header bands

# Authenticates to the attached Databricks SQL warehouse using OAuth (M2M via SDK Config).
# All remediation actions are DRY_RUN by default and recorded in action_audit; no table data is deleted.
# """

# from __future__ import annotations

# import json
# import os
# from datetime import datetime, timezone

# import altair as alt
# import pandas as pd
# import streamlit as st
# from databricks import sql
# from databricks.sdk.core import Config

# # Palette constants
# DARK_NAVY = "#1A4D6D"
# STEEL_TEAL = "#2A7A9D"
# CERULEAN = "#4A9BBE"
# MUTED_SKY = "#7FB3C1"
# ICE_MIST = "#B3D7E0"
# CANVAS_BG = "#F4F9FB"
# CARD_TINT = "#EBF5F8"

# st.set_page_config(
#     page_title="DE-058 Pharma Migration Ops",
#     layout="wide",
#     page_icon="🧬",
# )

# # Custom CSS applying exact dark/light visual hierarchy for fast scanning
# st.markdown(
#     f"""
#     <style>
#       .stApp {{
#         background-color: {CANVAS_BG};
#       }}
#       /* Hero banner: deep navy anchor with crisp white type and cerulean accent bar */
#       .hero-banner {{
#         background: linear-gradient(120deg, {DARK_NAVY} 0%, {STEEL_TEAL} 72%, {CERULEAN} 100%);
#         padding: 1.35rem 1.75rem;
#         border-radius: 12px;
#         border-bottom: 4px solid {ICE_MIST};
#         margin-bottom: 1.15rem;
#         color: #FFFFFF;
#         box-shadow: 0 4px 14px rgba(26, 77, 109, 0.16);
#       }}
#       .hero-banner h1 {{
#         margin: 0 0 0.25rem 0;
#         font-size: 1.75rem;
#         font-weight: 700;
#         color: #FFFFFF;
#         letter-spacing: -0.01em;
#       }}
#       .hero-banner p {{
#         margin: 0;
#         font-size: 0.92rem;
#         color: {ICE_MIST};
#       }}
#       .hero-pill {{
#         display: inline-block;
#         background: rgba(179, 215, 224, 0.22);
#         border: 1px solid {ICE_MIST};
#         color: #FFFFFF;
#         border-radius: 999px;
#         padding: 0.15rem 0.65rem;
#         font-size: 0.76rem;
#         font-weight: 600;
#         margin-right: 0.45rem;
#         margin-top: 0.55rem;
#       }}
#       /* KPI Cards: light Ice Mist tint, top Cerulean/Navy accent, deep navy value */
#       .kpi-card {{
#         background: #FFFFFF;
#         border: 1px solid {ICE_MIST};
#         border-top: 4px solid {STEEL_TEAL};
#         border-radius: 10px;
#         padding: 0.95rem 1.1rem;
#         box-shadow: 0 2px 6px rgba(26, 77, 109, 0.06);
#       }}
#       .kpi-card.critical {{
#         border-top-color: {DARK_NAVY};
#         background: linear-gradient(180deg, {CARD_TINT} 0%, #FFFFFF 45%);
#       }}
#       .kpi-label {{
#         font-size: 0.78rem;
#         font-weight: 600;
#         text-transform: uppercase;
#         letter-spacing: 0.05em;
#         color: {STEEL_TEAL};
#         margin-bottom: 0.25rem;
#       }}
#       .kpi-value {{
#         font-size: 1.65rem;
#         font-weight: 700;
#         color: {DARK_NAVY};
#         line-height: 1.2;
#       }}
#       .kpi-sub {{
#         font-size: 0.76rem;
#         color: {CERULEAN};
#         margin-top: 0.2rem;
#       }}
#       /* Section headings */
#       .section-header {{
#         color: {DARK_NAVY};
#         font-size: 1.05rem;
#         font-weight: 700;
#         border-left: 4px solid {CERULEAN};
#         padding-left: 0.6rem;
#         margin: 1.1rem 0 0.55rem 0;
#       }}
#       /* Tabs styling */
#       .stTabs [data-baseweb="tab-list"] {{
#         gap: 6px;
#         background-color: {CARD_TINT};
#         padding: 6px;
#         border-radius: 10px;
#         border: 1px solid {ICE_MIST};
#       }}
#       .stTabs [data-baseweb="tab"] {{
#         color: {DARK_NAVY};
#         font-weight: 600;
#         border-radius: 7px;
#         padding: 0.45rem 1rem;
#       }}
#       .stTabs [aria-selected="true"] {{
#         background-color: {DARK_NAVY} !important;
#         color: #FFFFFF !important;
#       }}
#       /* Grounding badges */
#       .badge-pass {{
#         background-color: {CARD_TINT};
#         border: 1.5px solid {STEEL_TEAL};
#         border-left: 6px solid {DARK_NAVY};
#         color: {DARK_NAVY};
#         padding: 0.7rem 1rem;
#         border-radius: 8px;
#         font-weight: 600;
#         margin-bottom: 0.75rem;
#       }}
#       .badge-fail {{
#         background-color: #FDECEF;
#         border: 1.5px solid #C93B4B;
#         border-left: 6px solid #8B1E2D;
#         color: #7A1A27;
#         padding: 0.7rem 1rem;
#         border-radius: 8px;
#         font-weight: 600;
#         margin-bottom: 0.75rem;
#       }}
#       /* Primary action buttons */
#       .stButton > button, .stFormSubmitButton > button {{
#         background-color: {STEEL_TEAL};
#         color: #FFFFFF;
#         border: 1px solid {DARK_NAVY};
#         border-radius: 8px;
#         font-weight: 600;
#       }}
#       .stButton > button:hover, .stFormSubmitButton > button:hover {{
#         background-color: {DARK_NAVY};
#         color: #FFFFFF;
#         border-color: {DARK_NAVY};
#       }}
#       /* Legend bar */
#       .legend-strip {{
#         background-color: #FFFFFF;
#         border: 1px solid {ICE_MIST};
#         border-radius: 8px;
#         padding: 0.45rem 0.85rem;
#         font-size: 0.8rem;
#         color: {DARK_NAVY};
#         margin-bottom: 0.85rem;
#       }}
#       .swatch {{
#         display: inline-block;
#         width: 11px;
#         height: 11px;
#         border-radius: 3px;
#         margin-right: 4px;
#         vertical-align: middle;
#       }}
#       /* Dataframes & JSON containers */
#       [data-testid="stDataFrame"], [data-testid="stJson"] {{
#         border: 1px solid {ICE_MIST};
#         border-radius: 8px;
#         background: #FFFFFF;
#       }}
#       h1, h2, h3, label {{
#         color: {DARK_NAVY} !important;
#       }}
#     </style>
#     """,
#     unsafe_allow_html=True,
# )

# WAREHOUSE_ID = os.getenv("WAREHOUSE_ID", "af4e40081cabf387")
# CATALOG = os.getenv("CATALOG", "manasadevi_j")
# CTRL = os.getenv("CONTROL_SCHEMA", "pharma_migration")
# BRONZE = os.getenv("BRONZE_SCHEMA", "bronze")
# SILVER = os.getenv("SILVER_SCHEMA", "silver")
# GOLD = os.getenv("GOLD_SCHEMA", "gold")


# def T(layer: str, table: str) -> str:
#     schema = {"control": CTRL, "bronze": BRONZE, "silver": SILVER, "gold": GOLD}[layer]
#     return f"`{CATALOG}`.`{schema}`.`{table}`"


# def render_kpi(col, label: str, value: str, sub: str = "", critical: bool = False) -> None:
#     cls = "kpi-card critical" if critical else "kpi-card"
#     col.markdown(
#         f"""
#         <div class="{cls}">
#           <div class="kpi-label">{label}</div>
#           <div class="kpi-value">{value}</div>
#           <div class="kpi-sub">{sub}</div>
#         </div>
#         """,
#         unsafe_allow_html=True,
#     )


# @st.cache_resource(ttl=300)
# def get_conn():
#     cfg = Config()
#     host = cfg.host.replace("https://", "").replace("http://", "").rstrip("/")
#     return sql.connect(
#         server_hostname=host,
#         http_path=f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
#         credentials_provider=lambda: cfg.authenticate,
#     )


# def run_query(query: str) -> pd.DataFrame:
#     with get_conn().cursor() as cur:
#         cur.execute(query)
#         cols = [d[0] for d in cur.description] if cur.description else []
#         rows = cur.fetchall() if cur.description else []
#     return pd.DataFrame(rows, columns=cols)


# def run_exec(query: str) -> None:
#     with get_conn().cursor() as cur:
#         cur.execute(query)


# def esc(val: str) -> str:
#     return str(val).replace("\\", "\\\\").replace("'", "\\'")


# # Hero banner
# st.markdown(
#     f"""
#     <div class="hero-banner">
#       <h1>DE-058 Pharma Historical Data Migration Factory</h1>
#       <p>Governed Bronze &rarr; Silver &rarr; Gold lakehouse with deterministic DQ rules, anomaly scoring, grounded AI summaries, and DRY_RUN approvals.</p>
#       <span class="hero-pill">Catalog: {CATALOG}</span>
#       <span class="hero-pill">Warehouse: {WAREHOUSE_ID}</span>
#       <span class="hero-pill">Mode: DRY_RUN Safe Governance</span>
#     </div>
#     """,
#     unsafe_allow_html=True,
# )

# # Color legend strip so reviewers grasp the dark->light meaning immediately
# st.markdown(
#     f"""
#     <div class="legend-strip">
#       <strong>Visual Hierarchy:</strong> &nbsp;
#       <span class="swatch" style="background:{DARK_NAVY};"></span>Critical / Breach (&ge;70) &nbsp;&nbsp;
#       <span class="swatch" style="background:{STEEL_TEAL};"></span>High / Action (40–69) &nbsp;&nbsp;
#       <span class="swatch" style="background:{CERULEAN};"></span>Moderate / Highlight (20–39) &nbsp;&nbsp;
#       <span class="swatch" style="background:{MUTED_SKY};"></span>Normal / Clean (&lt;20) &nbsp;&nbsp;
#       <span class="swatch" style="background:{ICE_MIST};border:1px solid {MUTED_SKY};"></span>Context Surface
#     </div>
#     """,
#     unsafe_allow_html=True,
# )

# tab_queue, tab_detail, tab_approve, tab_trace = st.tabs(
#     ["Exceptions Queue", "Exception Detail & AI Review", "Approve / Reject (DRY_RUN)", "Record Trace & Invariants"]
# )

# try:
#     exc_df = run_query(
#         f"""
#         SELECT exception_id, dataset, batch_id, exception_type, rule_id,
#                affected_records, ROUND(value_at_risk_usd, 2) AS value_at_risk_usd,
#                risk_score, ROUND(priority, 2) AS priority,
#                evidence, ai_summary, grounding_check, recommended_action, status
#         FROM {T("control", "exceptions")}
#         ORDER BY priority DESC
#         """
#     )
#     quar_cnt = int(run_query(f"SELECT COUNT(*) AS c FROM {T('silver', 'quarantine_records')}")["c"].iloc[0])
#     anom_df = run_query(
#         f"""
#         SELECT CONCAT(dataset, ' ', batch_id) AS dataset_batch, dataset, batch_id, risk_score, is_anomaly
#         FROM {T("control", "anomaly_scores")}
#         ORDER BY risk_score DESC
#         """
#     )
# except Exception as err:
#     st.error(f"Could not query SQL warehouse `{WAREHOUSE_ID}`: {err}")
#     st.stop()

# # ---------------------------------------------------------------------------
# # Tab 1: Exceptions Queue
# # ---------------------------------------------------------------------------
# with tab_queue:
#     open_df = exc_df[exc_df["status"] == "OPEN"]
#     ai_pass = int((exc_df["grounding_check"] == "PASS").sum())
#     ai_fail = int((exc_df["grounding_check"] == "FAIL").sum())

#     c1, c2, c3, c4 = st.columns(4)
#     render_kpi(c1, "Open Exceptions", f"{int(len(open_df))}", "Across faults F1–F9", critical=True)
#     render_kpi(c2, "Value at Risk (USD)", f"${open_df['value_at_risk_usd'].sum():,.2f}", "SQL-computed exposure", critical=True)
#     render_kpi(c3, "Quarantined Records", f"{quar_cnt}", "Zero silent data loss")
#     render_kpi(c4, "AI Grounding", f"{ai_pass} PASS / {ai_fail} FAIL", "Deterministic check (I5)")

#     st.markdown('<div class="section-header">Batch Anomaly Risk Overview (Threshold = 20.0)</div>', unsafe_allow_html=True)
#     anom_plot = anom_df.copy()
#     anom_plot["risk_tier"] = anom_plot["risk_score"].apply(
#         lambda s: "Critical (>=70)" if s >= 70 else ("High (40-69)" if s >= 40 else ("Moderate (20-39)" if s >= 20 else "Normal (<20)"))
#     )
#     risk_chart = (
#         alt.Chart(anom_plot)
#         .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
#         .encode(
#             x=alt.X("dataset_batch:N", sort="-y", title="Dataset & Batch", axis=alt.Axis(labelColor=DARK_NAVY, titleColor=DARK_NAVY, labelAngle=-20)),
#             y=alt.Y("risk_score:Q", title="Risk Score (0–100)", scale=alt.Scale(domain=[0, 105]), axis=alt.Axis(labelColor=DARK_NAVY, titleColor=DARK_NAVY, gridColor=ICE_MIST)),
#             color=alt.Color(
#                 "risk_tier:N",
#                 title="Risk Tier",
#                 scale=alt.Scale(
#                     domain=["Critical (>=70)", "High (40-69)", "Moderate (20-39)", "Normal (<20)"],
#                     range=[DARK_NAVY, STEEL_TEAL, CERULEAN, MUTED_SKY],
#                 ),
#             ),
#             tooltip=["dataset_batch", "risk_score", "is_anomaly", "risk_tier"],
#         )
#         .properties(height=250)
#     )
#     thr_rule = alt.Chart(pd.DataFrame({"y": [20.0]})).mark_rule(color=DARK_NAVY, strokeDash=[5, 4], strokeWidth=1.8).encode(y="y:Q")
#     st.altair_chart(risk_chart + thr_rule, use_container_width=True)

#     st.markdown('<div class="section-header">Prioritized Exceptions Queue</div>', unsafe_allow_html=True)
#     f1, f2, f3 = st.columns(3)
#     types = ["ALL"] + sorted(exc_df["exception_type"].dropna().unique().tolist())
#     statuses = ["ALL"] + sorted(exc_df["status"].dropna().unique().tolist())
#     sel_type = f1.selectbox("Exception Type", types)
#     sel_status = f2.selectbox("Status", statuses)
#     sel_ground = f3.selectbox("AI Grounding", ["ALL", "PASS", "FAIL", "NOT_RUN"])

#     filtered = exc_df.copy()
#     if sel_type != "ALL":
#         filtered = filtered[filtered["exception_type"] == sel_type]
#     if sel_status != "ALL":
#         filtered = filtered[filtered["status"] == sel_status]
#     if sel_ground == "NOT_RUN":
#         filtered = filtered[filtered["grounding_check"].isna()]
#     elif sel_ground != "ALL":
#         filtered = filtered[filtered["grounding_check"] == sel_ground]

#     show_cols = [
#         "exception_id", "dataset", "batch_id", "exception_type", "rule_id",
#         "affected_records", "value_at_risk_usd", "risk_score", "priority", "grounding_check", "status",
#     ]
#     st.dataframe(filtered[show_cols], use_container_width=True, hide_index=True)

# # ---------------------------------------------------------------------------
# # Tab 2: Exception Detail & AI Review
# # ---------------------------------------------------------------------------
# with tab_detail:
#     selected_id = st.selectbox("Select Exception", exc_df["exception_id"].tolist())
#     row = exc_df[exc_df["exception_id"] == selected_id].iloc[0]

#     m1, m2, m3, m4 = st.columns(4)
#     render_kpi(m1, "Exception Type", str(row["exception_type"]), f"Dataset: {row['dataset']}")
#     render_kpi(m2, "Rule ID", str(row["rule_id"]), f"Batch: {row['batch_id']}")
#     render_kpi(m3, "Risk Score", f"{row['risk_score']:.2f}", "One-sided robust z-score", critical=float(row["risk_score"]) >= 70)
#     render_kpi(m4, "Value at Risk", f"${row['value_at_risk_usd']:,.2f}", f"Affected rows: {int(row['affected_records'])}", critical=True)

#     st.markdown('<div class="section-header">AI Incident Explanation (Grounded in Evidence JSON)</div>', unsafe_allow_html=True)
#     g_status = row["grounding_check"]
#     if pd.isna(row["ai_summary"]) or not row["ai_summary"]:
#         st.info("No AI summary generated yet for this exception (budget cap = 3 per run, cached by evidence_hash).")
#     else:
#         if g_status == "PASS":
#             st.markdown(
#                 '<div class="badge-pass">&#10004; GROUNDING CHECK: PASS &mdash; every number in this summary appears verbatim in stored evidence JSON.</div>',
#                 unsafe_allow_html=True,
#             )
#         else:
#             st.markdown(
#                 '<div class="badge-fail">&#9888; GROUNDING CHECK: FAIL (UNVERIFIED) &mdash; at least one number (e.g., rounded abbreviation) was not matched verbatim in evidence JSON.</div>',
#                 unsafe_allow_html=True,
#             )
#         try:
#             parsed = json.loads(row["ai_summary"])
#             st.write(f"**Summary:** {parsed.get('summary', '')}")
#             st.write(f"**Likely Cause:** {parsed.get('likely_cause', '')}")
#             st.write(f"**Recommended Next Action:** {parsed.get('next_action', '')}")
#         except Exception:
#             st.code(row["ai_summary"])

#     col_ev, col_z = st.columns([1.15, 1.0])
#     ev = json.loads(row["evidence"]) if row["evidence"] else {}
#     with col_ev:
#         st.markdown('<div class="section-header">Evidence JSON (SQL/Python Computed)</div>', unsafe_allow_html=True)
#         st.json(ev)
#     with col_z:
#         if "batch_z_scores" in ev:
#             st.markdown('<div class="section-header">Batch Feature Robust Z-Scores</div>', unsafe_allow_html=True)
#             z_df = pd.DataFrame(
#                 [
#                     {
#                         "feature": k,
#                         "z_score": float(v),
#                         "direction": "Elevated (Risk)" if float(v) > 2 else ("Normal / Clean" if float(v) >= -2 else "Below Baseline"),
#                     }
#                     for k, v in ev["batch_z_scores"].items()
#                 ]
#             )
#             z_chart = (
#                 alt.Chart(z_df)
#                 .mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4)
#                 .encode(
#                     y=alt.Y("feature:N", sort="-x", title=None, axis=alt.Axis(labelColor=DARK_NAVY)),
#                     x=alt.X("z_score:Q", title="Robust Z-Score", axis=alt.Axis(labelColor=DARK_NAVY, titleColor=DARK_NAVY, gridColor=ICE_MIST)),
#                     color=alt.Color(
#                         "direction:N",
#                         title=None,
#                         scale=alt.Scale(
#                             domain=["Elevated (Risk)", "Normal / Clean", "Below Baseline"],
#                             range=[DARK_NAVY, CERULEAN, ICE_MIST],
#                         ),
#                     ),
#                     tooltip=["feature", "z_score", "direction"],
#                 )
#                 .properties(height=260)
#             )
#             st.altair_chart(z_chart, use_container_width=True)

#     st.markdown('<div class="section-header">Affected Quarantined Records Sample</div>', unsafe_allow_html=True)
#     q_sample = run_query(
#         f"""
#         SELECT dataset, batch_id, record_key, rule_id, reason, raw_payload
#         FROM {T("silver", "quarantine_records")}
#         WHERE dataset = '{esc(row["dataset"])}' AND batch_id = '{esc(row["batch_id"])}'
#           AND rule_id = '{esc(row["rule_id"])}'
#         LIMIT 20
#         """
#     )
#     if len(q_sample) > 0:
#         st.dataframe(q_sample, use_container_width=True, hide_index=True)
#     else:
#         st.caption("No row-level quarantine entries directly tied to this rule (batch-level F1/F2/F6/F7/F8/F9).")

# # ---------------------------------------------------------------------------
# # Tab 3: Approve / Reject (DRY_RUN)
# # ---------------------------------------------------------------------------
# with tab_approve:
#     st.markdown('<div class="section-header">Approval Queue (`action_audit` &mdash; DRY_RUN Only)</div>', unsafe_allow_html=True)
#     actions_df = run_query(
#         f"""
#         SELECT action_id, exception_id, proposed_action, mode, status, approver, decided_at, result
#         FROM {T("control", "action_audit")}
#         ORDER BY status ASC, action_id ASC
#         """
#     )
#     a1, a2, a3 = st.columns(3)
#     render_kpi(a1, "Pending Actions", str(int((actions_df["status"] == "PENDING").sum())), "Awaiting human review", critical=True)
#     render_kpi(a2, "Approved (DRY_RUN)", str(int((actions_df["status"] == "APPROVED").sum())), "Simulated, non-destructive")
#     render_kpi(a3, "Rejected", str(int((actions_df["status"] == "REJECTED").sum())), "Audited decision")

#     st.dataframe(actions_df, use_container_width=True, hide_index=True)

#     pending_ids = actions_df[actions_df["status"] == "PENDING"]["action_id"].tolist()
#     if pending_ids:
#         with st.form("approval_form"):
#             act_id = st.selectbox("Select PENDING Action", pending_ids)
#             approver = st.text_input("Approver Name / Email", value="manasadevi.j@diggibyte.com")
#             note = st.text_input("Decision Note", value="Reviewed evidence; approving DRY_RUN plan only.")
#             col_a, col_b = st.columns(2)
#             approve_btn = col_a.form_submit_button("Approve (DRY_RUN)")
#             reject_btn = col_b.form_submit_button("Reject")

#             if approve_btn or reject_btn:
#                 new_status = "APPROVED" if approve_btn else "REJECTED"
#                 act_row = actions_df[actions_df["action_id"] == act_id].iloc[0]
#                 dry_result = {
#                     "mode": "DRY_RUN",
#                     "decision": new_status,
#                     "note": note,
#                     "would_modify_tables": False,
#                     "decided_at_utc": datetime.now(timezone.utc).isoformat(),
#                     "proposed_action": str(act_row["proposed_action"]),
#                 }
#                 run_exec(
#                     f"""
#                     UPDATE {T("control", "action_audit")}
#                     SET status = '{new_status}',
#                         approver = '{esc(approver)}',
#                         decided_at = current_timestamp(),
#                         result = '{esc(json.dumps(dry_result))}'
#                     WHERE action_id = '{esc(act_id)}'
#                     """
#                 )
#                 st.success(f"Action `{act_id}` marked **{new_status}** (DRY_RUN result saved). Refresh to view updated queue.")
#     else:
#         st.info("No PENDING actions remain in `action_audit`.")

# # ---------------------------------------------------------------------------
# # Tab 4: Record Trace & Invariants
# # ---------------------------------------------------------------------------
# with tab_trace:
#     st.markdown('<div class="section-header">End-to-End Record Trace (Bronze &rarr; Silver &rarr; Gold)</div>', unsafe_allow_html=True)
#     trace_id = st.text_input("Event ID to trace", value="E-B001-00001")
#     if trace_id.strip():
#         trace_df = run_query(
#             f"""
#             SELECT b.event_id, b._batch_id AS bronze_batch, b._source_file AS bronze_file,
#                    b._row_hash AS bronze_hash, s.product_id, s.quantity, s.amount,
#                    g.product_name, g.region, g.channel
#             FROM {T("bronze", "bronze_sales_events")} AS b
#             LEFT JOIN {T("silver", "silver_sales_events")} AS s
#               ON b.event_id = s.event_id AND b._row_hash = s._row_hash
#             LEFT JOIN {T("gold", "gold_fact_sales")} AS g
#               ON s.event_id = g.event_id AND s._row_hash = g._row_hash
#             WHERE b.event_id = '{esc(trace_id.strip())}'
#             """
#         )
#         st.dataframe(trace_df, use_container_width=True, hide_index=True)

#     st.markdown('<div class="section-header">Invariants I1&ndash;I5 (Latest Check)</div>', unsafe_allow_html=True)
#     st.dataframe(
#         run_query(
#             f"""
#             SELECT invariant_id, name, passed, details, checked_at
#             FROM {T("control", "validation_results")}
#             ORDER BY checked_at DESC, invariant_id
#             LIMIT 5
#             """
#         ),
#         use_container_width=True,
#         hide_index=True,
#     )

#     col_l, col_r = st.columns(2)
#     with col_l:
#         st.markdown('<div class="section-header">5-Term Conservation (`recon_results`)</div>', unsafe_allow_html=True)
#         st.dataframe(
#             run_query(f"SELECT * FROM {T('control', 'recon_results')} ORDER BY dataset, batch_id"),
#             use_container_width=True,
#             hide_index=True,
#         )
#     with col_r:
#         st.markdown('<div class="section-header">Scoring Evaluation (`scoring_eval`)</div>', unsafe_allow_html=True)
#         st.dataframe(
#             run_query(f"SELECT * FROM {T('control', 'scoring_eval')} ORDER BY threshold"),
#             use_container_width=True,
#             hide_index=True,
#         )

"""DE-058 Pharma Historical Data Migration Factory - Operations & Approval App (Streamlit).

Design system
  Neutral slate surfaces with a single deep-teal accent. Colour is reserved for meaning:
  red = critical, orange = high, blue = moderate, grey = normal. Nothing is decorative.

Authenticates to the attached Databricks SQL warehouse using OAuth (M2M via SDK Config).
All remediation actions are DRY_RUN by default and recorded in action_audit; no table data is deleted.
"""

from __future__ import annotations

import html
import json
import os
from datetime import datetime, timezone

import altair as alt
import pandas as pd
import streamlit as st
from databricks import sql
from databricks.sdk.core import Config

# ---------------------------------------------------------------------------
# Design tokens
# ---------------------------------------------------------------------------
INK = "#101828"          # headings, key numbers
TEXT = "#344054"         # body
MUTED = "#667085"        # secondary text, axis labels
BORDER = "#E4E7EC"       # hairlines
GRID = "#EAECF0"         # chart gridlines
BG = "#F7F8FA"           # page background
SURFACE = "#FFFFFF"      # panels
ACCENT = "#0B5C7D"       # actions, active tab, selected state

SEV_CRITICAL = "#B42318"
SEV_HIGH = "#DC6803"
SEV_MODERATE = "#2E6DA4"
SEV_NORMAL = "#98A2B3"
OK = "#067647"
OK_BG = "#ECFDF3"
WARN_BG = "#FEF3F2"

FONT = "'IBM Plex Sans', 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"

st.set_page_config(
    page_title="Pharma migration operations",
    layout="wide",
    page_icon="◼",
)

st.markdown(
    f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap');

      html, body, .stApp, p, label, input, textarea, button, select,
      h1, h2, h3, h4, [data-testid="stMarkdownContainer"] {{
        font-family: {FONT};
      }}
      .stApp {{ background: {BG}; color: {TEXT}; }}
      .block-container {{ max-width: 1360px; padding-top: 1.25rem; padding-bottom: 3rem; }}
      footer {{ visibility: hidden; }}
      [data-testid="stHeader"] {{ background: transparent; }}

      /* Top bar */
      .topbar {{
        display: flex; align-items: flex-end; justify-content: space-between; gap: 1.5rem;
        padding: 0.25rem 0 1rem 0; margin-bottom: 0.75rem; border-bottom: 1px solid {BORDER};
      }}
      .topbar .title {{ font-size: 1.4rem; font-weight: 600; color: {INK}; letter-spacing: -0.01em; }}
      .topbar .subtitle {{ font-size: 0.85rem; color: {MUTED}; margin-top: 0.2rem; }}
      .topbar .meta {{ display: flex; gap: 1.5rem; align-items: flex-end; flex-wrap: wrap; }}
      .meta-item {{ font-size: 0.78rem; color: {MUTED}; line-height: 1.3; }}
      .meta-item b {{ display: block; font-size: 0.84rem; font-weight: 500; color: {INK}; }}
      .mode-pill {{
        display: inline-flex; align-items: center; gap: 0.4rem;
        font-size: 0.8rem; font-weight: 500; color: {INK};
        border: 1px solid {BORDER}; background: {SURFACE}; border-radius: 999px; padding: 0.25rem 0.7rem;
      }}
      .mode-pill::before {{ content: ""; width: 7px; height: 7px; border-radius: 50%; background: {SEV_HIGH}; }}

      /* Tabs: underline style */
      .stTabs [data-baseweb="tab-list"] {{ gap: 1.5rem; border-bottom: 1px solid {BORDER}; background: transparent; padding: 0; }}
      .stTabs [data-baseweb="tab"] {{
        height: 2.6rem; padding: 0 0.1rem; background: transparent; border-radius: 0;
        font-weight: 500; color: {MUTED};
      }}
      .stTabs [aria-selected="true"] {{ color: {INK}; }}
      .stTabs [data-baseweb="tab-highlight"] {{ background-color: {ACCENT}; height: 2px; }}
      .stTabs [data-baseweb="tab-border"] {{ display: none; }}

      /* KPI strip: one bordered panel, divided columns */
      .kpi-strip {{
        display: grid; grid-template-columns: repeat(var(--cols), minmax(0, 1fr));
        background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; margin: 0.25rem 0 1.25rem 0;
      }}
      .kpi {{ padding: 1rem 1.25rem; border-left: 1px solid {BORDER}; min-width: 0; }}
      .kpi:first-child {{ border-left: none; }}
      .kpi-label {{ font-size: 0.8rem; color: {MUTED}; margin-bottom: 0.35rem; }}
      .kpi-value {{
        font-size: 1.6rem; font-weight: 600; color: {INK}; line-height: 1.15;
        font-variant-numeric: tabular-nums; overflow-wrap: anywhere;
      }}
      .kpi-value.alert {{ color: {SEV_CRITICAL}; }}
      .kpi-note {{ font-size: 0.78rem; color: {MUTED}; margin-top: 0.3rem; }}

      /* Section headings */
      .section {{ margin: 1.5rem 0 0.6rem 0; }}
      .section .h {{ font-size: 0.98rem; font-weight: 600; color: {INK}; }}
      .section .d {{ font-size: 0.82rem; color: {MUTED}; margin-top: 0.1rem; }}

      /* Inline notices */
      .notice {{
        border: 1px solid {BORDER}; border-left-width: 3px; border-radius: 6px;
        padding: 0.65rem 0.9rem; font-size: 0.88rem; margin-bottom: 0.9rem; color: {INK};
      }}
      .notice.pass {{ border-left-color: {OK}; background: {OK_BG}; }}
      .notice.fail {{ border-left-color: {SEV_CRITICAL}; background: {WARN_BG}; }}
      .field-label {{ font-size: 0.78rem; color: {MUTED}; margin-top: 0.8rem; }}
      .field-value {{ font-size: 0.93rem; color: {INK}; line-height: 1.5; }}

      /* Containers, tables, inputs */
      [data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border-color: {BORDER}; border-radius: 8px; }}
      [data-testid="stDataFrame"], [data-testid="stJson"] {{
        border: 1px solid {BORDER}; border-radius: 8px; background: {SURFACE};
      }}
      [data-testid="stForm"] {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; padding: 1.1rem 1.25rem; }}
      div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {{ border-color: {BORDER}; border-radius: 6px; background: {SURFACE}; }}
      label, [data-testid="stWidgetLabel"] p {{ font-size: 0.82rem !important; color: {MUTED} !important; font-weight: 500; }}
      [data-testid="stCaptionContainer"] {{ color: {MUTED}; }}

      /* Buttons */
      button[kind="primary"], button[data-testid="stBaseButton-primary"],
      button[data-testid="stBaseButton-primaryFormSubmit"] {{
        background: {ACCENT}; border: 1px solid {ACCENT}; color: #FFFFFF; border-radius: 6px; font-weight: 500;
      }}
      button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover,
      button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{ background: #094A66; border-color: #094A66; color: #FFFFFF; }}
      button[kind="secondary"], button[data-testid="stBaseButton-secondary"],
      button[data-testid="stBaseButton-secondaryFormSubmit"] {{
        background: {SURFACE}; border: 1px solid #D0D5DD; color: {INK}; border-radius: 6px; font-weight: 500;
      }}
      button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover,
      button[data-testid="stBaseButton-secondaryFormSubmit"]:hover {{ border-color: {INK}; color: {INK}; background: {BG}; }}
      button:focus-visible {{ outline: 2px solid {ACCENT}; outline-offset: 2px; }}
    </style>
    """,
    unsafe_allow_html=True,
)

WAREHOUSE_ID = os.getenv("WAREHOUSE_ID", "af4e40081cabf387")
CATALOG = os.getenv("CATALOG", "manasadevi_j")
CTRL = os.getenv("CONTROL_SCHEMA", "pharma_migration")
BRONZE = os.getenv("BRONZE_SCHEMA", "bronze")
SILVER = os.getenv("SILVER_SCHEMA", "silver")
GOLD = os.getenv("GOLD_SCHEMA", "gold")


def T(layer: str, table: str) -> str:
    schema = {"control": CTRL, "bronze": BRONZE, "silver": SILVER, "gold": GOLD}[layer]
    return f"`{CATALOG}`.`{schema}`.`{table}`"


# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------
def section(title: str, description: str = "") -> None:
    desc = f'<div class="d">{description}</div>' if description else ""
    st.markdown(f'<div class="section"><div class="h">{title}</div>{desc}</div>', unsafe_allow_html=True)


def kpi_strip(items: list[tuple]) -> None:
    """items: (label, value, note, alert) tuples rendered as one divided panel."""
    cells = ""
    for label, value, note, *rest in items:
        alert = bool(rest[0]) if rest else False
        cls = "kpi-value alert" if alert else "kpi-value"
        cells += (
            f'<div class="kpi"><div class="kpi-label">{html.escape(str(label))}</div>'
            f'<div class="{cls}">{html.escape(str(value))}</div>'
            f'<div class="kpi-note">{html.escape(str(note))}</div></div>'
        )
    st.markdown(f'<div class="kpi-strip" style="--cols:{len(items)}">{cells}</div>', unsafe_allow_html=True)


def style_chart(chart: alt.Chart | alt.LayerChart) -> alt.Chart | alt.LayerChart:
    return (
        chart.configure(background=SURFACE, font=FONT)
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=MUTED, titleColor=MUTED, labelFontSize=11, titleFontSize=11, titleFontWeight=500,
            gridColor=GRID, domain=False, tickColor=GRID,
        )
        .configure_legend(labelColor=TEXT, titleColor=MUTED, labelFontSize=11, titleFontSize=11, orient="top", symbolType="square")
    )


def risk_tier(score: float) -> str:
    if score >= 70:
        return "Critical (70+)"
    if score >= 40:
        return "High (40-69)"
    if score >= 20:
        return "Moderate (20-39)"
    return "Normal (below 20)"


TIER_DOMAIN = ["Critical (70+)", "High (40-69)", "Moderate (20-39)", "Normal (below 20)"]
TIER_RANGE = [SEV_CRITICAL, SEV_HIGH, SEV_MODERATE, SEV_NORMAL]


@st.cache_resource(ttl=300)
def get_conn():
    cfg = Config()
    host = cfg.host.replace("https://", "").replace("http://", "").rstrip("/")
    return sql.connect(
        server_hostname=host,
        http_path=f"/sql/1.0/warehouses/{WAREHOUSE_ID}",
        credentials_provider=lambda: cfg.authenticate,
    )


def run_query(query: str) -> pd.DataFrame:
    with get_conn().cursor() as cur:
        cur.execute(query)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchall() if cur.description else []
    return pd.DataFrame(rows, columns=cols)


def run_exec(query: str) -> None:
    with get_conn().cursor() as cur:
        cur.execute(query)


def esc(val: str) -> str:
    return str(val).replace("\\", "\\\\").replace("'", "\\'")


# ---------------------------------------------------------------------------
# Top bar
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="topbar">
      <div>
        <div class="title">Pharma migration operations</div>
        <div class="subtitle">DE-058 historical data migration: review data-quality exceptions, check AI summaries against evidence, and record approvals.</div>
      </div>
      <div class="meta">
        <div class="meta-item">Catalog<b>{html.escape(CATALOG)}</b></div>
        <div class="meta-item">Warehouse<b>{html.escape(WAREHOUSE_ID)}</b></div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_queue, tab_detail, tab_approve, tab_trace = st.tabs(
    ["Exceptions", "Exception review", "Approvals", "Lineage and checks"]
)

try:
    exc_df = run_query(
        f"""
        SELECT exception_id, dataset, batch_id, exception_type, rule_id,
               affected_records, ROUND(value_at_risk_usd, 2) AS value_at_risk_usd,
               risk_score, ROUND(priority, 2) AS priority,
               evidence, ai_summary, grounding_check, recommended_action, status
        FROM {T("control", "exceptions")}
        ORDER BY priority DESC
        """
    )
    quar_cnt = int(run_query(f"SELECT COUNT(*) AS c FROM {T('silver', 'quarantine_records')}")["c"].iloc[0])
    anom_df = run_query(
        f"""
        SELECT CONCAT(dataset, ' ', batch_id) AS dataset_batch, dataset, batch_id, risk_score, is_anomaly
        FROM {T("control", "anomaly_scores")}
        ORDER BY risk_score DESC
        """
    )
except Exception as err:
    st.error(f"Couldn't query SQL warehouse `{WAREHOUSE_ID}`. Check that it is running and this app has access. Details: {err}")
    st.stop()

# ---------------------------------------------------------------------------
# Tab 1: Exceptions
# ---------------------------------------------------------------------------
with tab_queue:
    open_df = exc_df[exc_df["status"] == "OPEN"]
    ai_pass = int((exc_df["grounding_check"] == "PASS").sum())
    ai_fail = int((exc_df["grounding_check"] == "FAIL").sum())

    kpi_strip(
        [
            ("Open exceptions", f"{len(open_df):,}", "Across fault types F1 to F9", True),
            ("Value at risk", f"${open_df['value_at_risk_usd'].sum():,.2f}", "USD, computed in SQL", True),
            ("Quarantined records", f"{quar_cnt:,}", "Held back, none lost"),
            ("AI grounding", f"{ai_pass} pass / {ai_fail} fail", "Numbers checked against evidence"),
        ]
    )

    section("Batch risk scores", "Batches scoring 20 or higher are flagged as anomalies.")
    anom_plot = anom_df.copy()
    anom_plot["risk_score"] = anom_plot["risk_score"].astype(float)
    anom_plot["risk_tier"] = anom_plot["risk_score"].apply(risk_tier)
    bars = (
        alt.Chart(anom_plot)
        .mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2, size=28)
        .encode(
            x=alt.X("dataset_batch:N", sort="-y", title=None, axis=alt.Axis(labelAngle=-30, grid=False)),
            y=alt.Y("risk_score:Q", title="Risk score", scale=alt.Scale(domain=[0, 105])),
            color=alt.Color("risk_tier:N", title=None, scale=alt.Scale(domain=TIER_DOMAIN, range=TIER_RANGE)),
            tooltip=[
                alt.Tooltip("dataset_batch:N", title="Batch"),
                alt.Tooltip("risk_score:Q", title="Risk score", format=".1f"),
                alt.Tooltip("risk_tier:N", title="Tier"),
                alt.Tooltip("is_anomaly:N", title="Anomaly"),
            ],
        )
    )
    thr_df = pd.DataFrame({"y": [20.0], "label": ["Anomaly threshold (20)"]})
    thr_rule = alt.Chart(thr_df).mark_rule(color=INK, strokeDash=[4, 4], strokeWidth=1).encode(y="y:Q")
    thr_text = (
        alt.Chart(thr_df)
        .mark_text(align="left", dx=4, dy=-6, color=MUTED, fontSize=11)
        .encode(y="y:Q", text="label:N", x=alt.value(0))
    )
    st.altair_chart(style_chart((bars + thr_rule + thr_text).properties(height=260)), use_container_width=True)

    section("Exception queue", "Sorted by priority. Filter to narrow the list.")
    f1, f2, f3 = st.columns(3)
    types = ["All"] + sorted(exc_df["exception_type"].dropna().unique().tolist())
    statuses = ["All"] + sorted(exc_df["status"].dropna().unique().tolist())
    sel_type = f1.selectbox("Exception type", types)
    sel_status = f2.selectbox("Status", statuses)
    sel_ground = f3.selectbox("AI grounding", ["All", "PASS", "FAIL", "Not run"])

    filtered = exc_df.copy()
    if sel_type != "All":
        filtered = filtered[filtered["exception_type"] == sel_type]
    if sel_status != "All":
        filtered = filtered[filtered["status"] == sel_status]
    if sel_ground == "Not run":
        filtered = filtered[filtered["grounding_check"].isna()]
    elif sel_ground != "All":
        filtered = filtered[filtered["grounding_check"] == sel_ground]

    show_cols = [
        "exception_id", "dataset", "batch_id", "exception_type", "rule_id",
        "affected_records", "value_at_risk_usd", "risk_score", "priority", "grounding_check", "status",
    ]
    table = filtered[show_cols].copy()
    for c in ("risk_score", "priority", "value_at_risk_usd"):
        table[c] = pd.to_numeric(table[c], errors="coerce")
    st.caption(f"{len(table):,} of {len(exc_df):,} exceptions")
    st.dataframe(
        table,
        use_container_width=True,
        hide_index=True,
        column_config={
            "exception_id": st.column_config.TextColumn("Exception"),
            "dataset": st.column_config.TextColumn("Dataset"),
            "batch_id": st.column_config.TextColumn("Batch"),
            "exception_type": st.column_config.TextColumn("Type"),
            "rule_id": st.column_config.TextColumn("Rule"),
            "affected_records": st.column_config.NumberColumn("Affected records", format="%d"),
            "value_at_risk_usd": st.column_config.NumberColumn("Value at risk", format="dollar"),
            "risk_score": st.column_config.ProgressColumn("Risk score", min_value=0, max_value=100, format="%.1f"),
            "priority": st.column_config.NumberColumn("Priority", format="%.2f"),
            "grounding_check": st.column_config.TextColumn("AI grounding"),
            "status": st.column_config.TextColumn("Status"),
        },
    )

# ---------------------------------------------------------------------------
# Tab 2: Exception review
# ---------------------------------------------------------------------------
with tab_detail:
    selected_id = st.selectbox("Exception", exc_df["exception_id"].tolist())
    row = exc_df[exc_df["exception_id"] == selected_id].iloc[0]
    risk_val = float(row["risk_score"])

    kpi_strip(
        [
            ("Exception type", str(row["exception_type"]), f"Dataset {row['dataset']}"),
            ("Rule", str(row["rule_id"]), f"Batch {row['batch_id']}"),
            ("Risk score", f"{risk_val:.2f}", "One-sided robust z-score", risk_val >= 70),
            ("Value at risk", f"${float(row['value_at_risk_usd']):,.2f}", f"{int(row['affected_records']):,} affected rows"),
        ]
    )

    section("AI explanation", "Generated from the evidence below. Every number is checked against it.")
    g_status = row["grounding_check"]
    with st.container(border=True):
        if pd.isna(row["ai_summary"]) or not row["ai_summary"]:
            st.markdown(
                '<div class="field-value">No AI summary for this exception yet. Summaries are capped at 3 per run and cached by evidence hash.</div>',
                unsafe_allow_html=True,
            )
        else:
            if g_status == "PASS":
                st.markdown(
                    '<div class="notice pass"><b>Grounding check passed.</b> Every number in this summary appears in the stored evidence.</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="notice fail"><b>Grounding check failed.</b> At least one number in this summary, for example a rounded figure, '
                    "doesn't match the stored evidence. Treat it as unverified.</div>",
                    unsafe_allow_html=True,
                )
            try:
                parsed = json.loads(row["ai_summary"])
                for label, key in (("Summary", "summary"), ("Likely cause", "likely_cause"), ("Recommended next action", "next_action")):
                    st.markdown(
                        f'<div class="field-label">{label}</div><div class="field-value">{html.escape(str(parsed.get(key, "")))}</div>',
                        unsafe_allow_html=True,
                    )
            except Exception:
                st.code(row["ai_summary"])

    col_ev, col_z = st.columns([1.15, 1.0])
    ev = json.loads(row["evidence"]) if row["evidence"] else {}
    with col_ev:
        section("Evidence", "Computed in SQL and Python.")
        st.json(ev)
    with col_z:
        if "batch_z_scores" in ev:
            section("Feature z-scores", "Robust z-score per feature for this batch. Above 2 is elevated.")
            z_df = pd.DataFrame(
                [
                    {
                        "feature": k,
                        "z_score": float(v),
                        "direction": "Elevated" if float(v) > 2 else ("Within range" if float(v) >= -2 else "Below baseline"),
                    }
                    for k, v in ev["batch_z_scores"].items()
                ]
            )
            z_chart = (
                alt.Chart(z_df)
                .mark_bar(cornerRadiusTopRight=2, cornerRadiusBottomRight=2, size=16)
                .encode(
                    y=alt.Y("feature:N", sort="-x", title=None, axis=alt.Axis(grid=False)),
                    x=alt.X("z_score:Q", title="Robust z-score"),
                    color=alt.Color(
                        "direction:N",
                        title=None,
                        scale=alt.Scale(
                            domain=["Elevated", "Within range", "Below baseline"],
                            range=[SEV_CRITICAL, SEV_NORMAL, SEV_MODERATE],
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("feature:N", title="Feature"),
                        alt.Tooltip("z_score:Q", title="Z-score", format=".2f"),
                        alt.Tooltip("direction:N", title="Reading"),
                    ],
                )
                .properties(height=max(180, 28 * len(z_df)))
            )
            st.altair_chart(style_chart(z_chart), use_container_width=True)

    section("Quarantined records", "Up to 20 rows tied to this exception's dataset, batch and rule.")
    q_sample = run_query(
        f"""
        SELECT dataset, batch_id, record_key, rule_id, reason, raw_payload
        FROM {T("silver", "quarantine_records")}
        WHERE dataset = '{esc(row["dataset"])}' AND batch_id = '{esc(row["batch_id"])}'
          AND rule_id = '{esc(row["rule_id"])}'
        LIMIT 20
        """
    )
    if len(q_sample) > 0:
        st.dataframe(q_sample, use_container_width=True, hide_index=True)
    else:
        st.caption("No row-level quarantine entries for this rule. It is checked at batch level (F1, F2, F6, F7, F8, F9).")

# ---------------------------------------------------------------------------
# Tab 3: Approvals
# ---------------------------------------------------------------------------
with tab_approve:
    actions_df = run_query(
        f"""
        SELECT action_id, exception_id, proposed_action, mode, status, approver, decided_at, result
        FROM {T("control", "action_audit")}
        ORDER BY status ASC, action_id ASC
        """
    )
    kpi_strip(
        [
            ("Pending", str(int((actions_df["status"] == "PENDING").sum())), "Waiting for review", True),
            ("Approved", str(int((actions_df["status"] == "APPROVED").sum())), "Decision recorded"),
            ("Rejected", str(int((actions_df["status"] == "REJECTED").sum())), "Decision recorded"),
        ]
    )

    section("Action audit", "Every decision is written to action_audit.")
    st.dataframe(
        actions_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "action_id": st.column_config.TextColumn("Action"),
            "exception_id": st.column_config.TextColumn("Exception"),
            "proposed_action": st.column_config.TextColumn("Proposed action", width="large"),
            "mode": st.column_config.TextColumn("Mode"),
            "status": st.column_config.TextColumn("Status"),
            "approver": st.column_config.TextColumn("Approver"),
            "decided_at": st.column_config.DatetimeColumn("Decided at", format="YYYY-MM-DD HH:mm"),
            "result": st.column_config.TextColumn("Result"),
        },
    )

    pending_ids = actions_df[actions_df["status"] == "PENDING"]["action_id"].tolist()
    section("Record a decision")
    if pending_ids:
        with st.form("approval_form"):
            act_id = st.selectbox("Pending action", pending_ids)
            fa, fb = st.columns(2)
            approver = fa.text_input("Approver", value="manasadevi.j@diggibyte.com")
            note = fb.text_input("Decision note", value="Reviewed evidence; approving remediation plan.")
            col_a, col_b, _ = st.columns([1, 1, 4])
            approve_btn = col_a.form_submit_button("Approve", type="primary")
            reject_btn = col_b.form_submit_button("Reject")

            if approve_btn or reject_btn:
                new_status = "APPROVED" if approve_btn else "REJECTED"
                act_row = actions_df[actions_df["action_id"] == act_id].iloc[0]
                decision_result = {
                    "decision": new_status,
                    "note": note,
                    "would_modify_tables": False,
                    "decided_at_utc": datetime.now(timezone.utc).isoformat(),
                    "proposed_action": str(act_row["proposed_action"]),
                }
                run_exec(
                    f"""
                    UPDATE {T("control", "action_audit")}
                    SET status = '{new_status}',
                        approver = '{esc(approver)}',
                        decided_at = current_timestamp(),
                        result = '{esc(json.dumps(decision_result))}'
                    WHERE action_id = '{esc(act_id)}'
                    """
                )
                st.success(f"Action {act_id} marked {new_status.lower()}. Refresh the page to update the queue.")
    else:
        st.info("No pending actions. Everything in action_audit has been decided.")

# ---------------------------------------------------------------------------
# Tab 4: Lineage and checks
# ---------------------------------------------------------------------------
with tab_trace:
    section("Record trace", "Follow one event from bronze through silver to gold.")
    trace_id = st.text_input("Event ID", value="E-B001-00001")
    if trace_id.strip():
        trace_df = run_query(
            f"""
            SELECT b.event_id, b._batch_id AS bronze_batch, b._source_file AS bronze_file,
                   b._row_hash AS bronze_hash, s.product_id, s.quantity, s.amount,
                   g.product_name, g.region, g.channel
            FROM {T("bronze", "bronze_sales_events")} AS b
            LEFT JOIN {T("silver", "silver_sales_events")} AS s
              ON b.event_id = s.event_id AND b._row_hash = s._row_hash
            LEFT JOIN {T("gold", "gold_fact_sales")} AS g
              ON s.event_id = g.event_id AND s._row_hash = g._row_hash
            WHERE b.event_id = '{esc(trace_id.strip())}'
            """
        )
        if len(trace_df) == 0:
            st.caption(f"No bronze record found for {trace_id.strip()}.")
        st.dataframe(trace_df, use_container_width=True, hide_index=True)

    section("Invariants I1 to I5", "Latest validation run.")
    st.dataframe(
        run_query(
            f"""
            SELECT invariant_id, name, passed, details, checked_at
            FROM {T("control", "validation_results")}
            ORDER BY checked_at DESC, invariant_id
            LIMIT 5
            """
        ),
        use_container_width=True,
        hide_index=True,
    )

    col_l, col_r = st.columns(2)
    with col_l:
        section("Five-term conservation", "Row counts reconcile across every stage (recon_results).")
        st.dataframe(
            run_query(f"SELECT * FROM {T('control', 'recon_results')} ORDER BY dataset, batch_id"),
            use_container_width=True,
            hide_index=True,
        )
    with col_r:
        section("Scoring evaluation", "Detection quality at each threshold (scoring_eval).")
        st.dataframe(
            run_query(f"SELECT * FROM {T('control', 'scoring_eval')} ORDER BY threshold"),
            use_container_width=True,
            hide_index=True,
        )
