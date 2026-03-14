

import streamlit as st
import os
import tempfile
from pathlib import Path

from pdf_parser       import extract_text, extract_images, get_pdf_summary
from ai_engine        import generate_ddr
from report_generator import build_report



st.set_page_config(
    page_title="DDR Report Generator | UrbanRoof",
    page_icon="🏠",
    layout="centered"
)

st.markdown("""
<style>
    .main-title { font-size: 2rem; font-weight: 700; color: #1F4E79; margin-bottom: 0; }
    .sub-title  { font-size: 1rem; color: #555; margin-top: 0; margin-bottom: 1.5rem; }
    .warning-box { background: #fff8e1; border-left: 4px solid #FFA000;
                   padding: 10px 14px; border-radius: 4px; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)



st.markdown('<p class="main-title">🏠 DDR Report Generator</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">UrbanRoof AI — Detailed Diagnostic Report from Inspection + Thermal Data</p>', unsafe_allow_html=True)
st.divider()


# ── Step 1: API Configuration ──────────────────────────────────────────────────
st.subheader("⚙️ AI Configuration")

col1, col2 = st.columns([2, 1])

with col1:
    provider = st.selectbox(
        "Select AI Provider",
        options=["groq", "openai", "anthropic", "gemini"],
        format_func=lambda x: {
            "groq":      "⭐ Groq (FREE — Recommended)",
            "openai":    "OpenAI (GPT-4o)",
            "anthropic": "Anthropic (Claude Sonnet)",
            "gemini":    "Google Gemini (1.5 Flash)"
        }[x]
    )

with col2:
    api_key = st.text_input(
        "API Key",
        type="password",
        placeholder="Paste your API key here"
    )

links = {
    "groq":      "https://console.groq.com",
    "openai":    "https://platform.openai.com/api-keys",
    "anthropic": "https://console.anthropic.com",
    "gemini":    "https://aistudio.google.com/app/apikey"
}
labels = {
    "groq":      "🆓 Get FREE Groq API key (no credit card needed)",
    "openai":    "🔑 Get OpenAI API key",
    "anthropic": "🔑 Get Anthropic API key",
    "gemini":    "🔑 Get Gemini API key"
}
st.caption(f"{labels[provider]} → [{links[provider]}]({links[provider]})")

# if provider == "groq":
#     st.info("✅ Groq is completely free with generous limits. Signup takes 2 minutes at console.groq.com")

# st.divider()


# ── Step 2: Upload Documents ───────────────────────────────────────────────────
st.subheader("📄 Upload Documents")

col_a, col_b = st.columns(2)

with col_a:
    st.markdown("**Inspection Report PDF**")
    inspection_file = st.file_uploader(
        "Upload Inspection Report", type=["pdf"],
        key="inspection", label_visibility="collapsed"
    )
    if inspection_file:
        st.success(f"✓ {inspection_file.name}")

with col_b:
    st.markdown("**Thermal Report PDF**")
    thermal_file = st.file_uploader(
        "Upload Thermal Report", type=["pdf"],
        key="thermal", label_visibility="collapsed"
    )
    if thermal_file:
        st.success(f"✓ {thermal_file.name}")

st.divider()


# ── Step 3: Generate ───────────────────────────────────────────────────────────
st.subheader("🚀  Generate Report")

if not api_key:
    st.markdown('<div class="warning-box">⚠️ Please enter your API key above before generating.</div>', unsafe_allow_html=True)
elif not inspection_file or not thermal_file:
    st.markdown('<div class="warning-box">⚠️ Please upload both PDFs above before generating.</div>', unsafe_allow_html=True)
else:
    if st.button("🔄 Generate DDR Report", type="primary", use_container_width=True):

        with tempfile.TemporaryDirectory() as tmpdir:
            insp_path  = os.path.join(tmpdir, "inspection.pdf")
            therm_path = os.path.join(tmpdir, "thermal.pdf")
            out_path   = os.path.join(tmpdir, "DDR_Report.docx")

            with open(insp_path,  "wb") as f: f.write(inspection_file.read())
            with open(therm_path, "wb") as f: f.write(thermal_file.read())

            progress = st.progress(0, text="Starting...")
            status   = st.empty()

            try:
                status.info("📊 Analysing document structure...")
                insp_summary  = get_pdf_summary(insp_path)
                therm_summary = get_pdf_summary(therm_path)
                progress.progress(10, text="Documents loaded...")

                with st.expander("📋 Document Info", expanded=False):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown("**Inspection Report**")
                        st.write(f"Pages: {insp_summary['pages']}")
                        st.write(f"Images: {insp_summary['images']}")
                        st.write(f"Readable text: {'Yes ✓' if insp_summary['readable'] else 'No ⚠️'}")
                    with c2:
                        st.markdown("**Thermal Report**")
                        st.write(f"Pages: {therm_summary['pages']}")
                        st.write(f"Images: {therm_summary['images']}")
                        st.write(f"Readable text: {'Yes ✓' if therm_summary['readable'] else 'No ⚠️'}")

                status.info("📖 Extracting text from PDFs...")
                insp_text  = extract_text(insp_path)
                therm_text = extract_text(therm_path)
                progress.progress(25, text="Text extracted...")

                status.info("🖼️ Extracting images...")
                insp_imgs  = extract_images(insp_path,  max_images=8)
                therm_imgs = extract_images(therm_path, max_images=10)
                progress.progress(40, text=f"Found {len(insp_imgs)} inspection + {len(therm_imgs)} thermal images...")

                status.info(f"🤖 Sending to {provider.upper()} AI for analysis...")
                ddr_data = generate_ddr(insp_text, therm_text)
                progress.progress(75, text="AI analysis complete...")

                status.info("📝 Building Word document...")
                build_report(ddr_data, insp_imgs, therm_imgs, out_path)
                progress.progress(95, text="Document built...")

                with open(out_path, "rb") as f:
                    docx_bytes = f.read()

                progress.progress(100, text="✅ Complete!")
                status.empty()

                st.success("✅ DDR Report generated successfully!")
                st.download_button(
                    label="⬇️  Download DDR_Report.docx",
                    data=docx_bytes,
                    file_name="DDR_Report.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )

                # ── Preview ────────────────────────────────────────────────────
                st.subheader("📋 Report Preview")

                with st.expander("🏠 Property Information", expanded=True):
                    info = ddr_data.get("property_info", {})
                    for k, v in info.items():
                        st.write(f"**{k.replace('_', ' ').title()}:** {v or 'Not Available'}")

                with st.expander("📝 Issue Summary"):
                    st.write(ddr_data.get("property_issue_summary", "Not Available"))

                with st.expander("🔍 Area-wise Observations"):
                    for area in ddr_data.get("area_wise_observations", []):
                        st.markdown(f"**{area.get('area_name', 'Unknown Area')}**")
                        st.write(f"• Issue: {area.get('negative_side', 'N/A')}")
                        st.write(f"• Source: {area.get('positive_side', 'N/A')}")
                        st.write(f"• Thermal: {area.get('thermal_finding', 'N/A')}")
                        sev = area.get('severity', 'N/A')
                        icon = "🔴" if sev.lower() == "high" else ("🟡" if sev.lower() == "medium" else "🟢")
                        st.write(f"• Severity: {icon} {sev}")
                        st.divider()

                with st.expander("⚠️ Severity Assessment"):
                    sev = ddr_data.get("severity_assessment", {})
                    st.write(f"**Overall:** {sev.get('overall', 'N/A')}")
                    st.write(sev.get("reasoning", "N/A"))

                with st.expander("🔧 Recommended Actions"):
                    for i, action in enumerate(ddr_data.get("recommended_actions", []), 1):
                        priority = action.get("priority", "Short-term")
                        icon = "🔴" if "immediate" in priority.lower() else ("🟡" if "short" in priority.lower() else "🟢")
                        st.write(f"**{i}. {action.get('action')}** — {icon} {priority}")
                        st.write(action.get("details", ""))

                with st.expander("ℹ️ Missing or Unclear Information"):
                    st.write(ddr_data.get("missing_or_unclear_info", "Not Available"))

            except Exception as e:
                progress.empty()
                status.empty()
                st.error(f"❌ Error: {e}")
                st.info("💡 Make sure your API key is correct and both PDFs contain readable text.")


# ── Footer ─────────────────────────────────────────────────────────────────────
st.divider()
st.caption("UrbanRoof AI DDR Generator | Built for Applied AI Builder Assignment")