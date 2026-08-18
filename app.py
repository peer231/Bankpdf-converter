import streamlit as st
import os

from parser import extract_transactions
from cleaner import clean_dataframe
from exporter import export_csv, export_excel


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="BankFlow - PDF to CSV",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# ============================================================
# LOAD CSS
# ============================================================

def load_css():

    css_file = os.path.join(
        os.path.dirname(__file__),
        "style.css"
    )

    with open(css_file, "r", encoding="utf-8") as f:
        css = f.read()

    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )


load_css()


# ============================================================
# HEADER
# ============================================================

st.title("🏦 BankFlow")

st.caption(
    "Bank Statement PDF → CSV / Excel Converter"
)


# ============================================================
# HERO
# ============================================================

st.info(
    "📄 Upload your bank statement PDF, "
    "extract transactions automatically, "
    "preview the data and download it as CSV or Excel."
)


# ============================================================
# FEATURES
# ============================================================

st.subheader("✨ What BankFlow Can Do")

col1, col2, col3 = st.columns(3)

with col1:

    with st.container(border=True):

        st.markdown("### 📄")

        st.markdown("**PDF Extraction**")

        st.caption(
            "Extract transaction tables "
            "from your bank statement."
        )


with col2:

    with st.container(border=True):

        st.markdown("### ⚡")

        st.markdown("**Fast Conversion**")

        st.caption(
            "Convert PDF transaction data "
            "into structured information."
        )


with col3:

    with st.container(border=True):

        st.markdown("### 📊")

        st.markdown("**CSV & Excel**")

        st.caption(
            "Download your converted "
            "transactions as CSV or Excel."
        )


# ============================================================
# UPLOAD SECTION
# ============================================================

st.divider()

st.subheader("📤 Upload Bank Statement")

st.write(
    "Select a PDF bank statement from your computer."
)


uploaded_file = st.file_uploader(
    "Choose your PDF file",
    type=["pdf"],
    help="Only PDF bank statements are supported."
)


# ============================================================
# WHEN FILE IS UPLOADED
# ============================================================

if uploaded_file is not None:

    st.success(
        f"✅ File uploaded successfully: {uploaded_file.name}"
    )


    # --------------------------------------------------------
    # FILE INFORMATION
    # --------------------------------------------------------

    file_size_kb = round(
        uploaded_file.size / 1024,
        2
    )

    info1, info2 = st.columns(2)

    with info1:

        st.metric(
            "File Name",
            uploaded_file.name
        )

    with info2:

        st.metric(
            "File Size",
            f"{file_size_kb} KB"
        )


    st.divider()


    # ========================================================
    # CONVERT BUTTON
    # ========================================================

    convert = st.button(
        "🚀 Convert PDF to CSV",
        type="primary",
        use_container_width=True
    )


    if convert:

        # ----------------------------------------------------
        # PROCESSING
        # ----------------------------------------------------

        progress = st.progress(0)

        status = st.empty()


        try:

            status.info(
                "📖 Reading PDF..."
            )

            progress.progress(25)


            # Extract transactions

            df = extract_transactions(
                uploaded_file
            )


            status.info(
                "🧹 Cleaning transaction data..."
            )

            progress.progress(60)


            # Clean dataframe

            df = clean_dataframe(df)


            progress.progress(100)


            status.success(
                "✅ PDF processing completed!"
            )


        except Exception as e:

            progress.empty()

            status.empty()

            st.error(
                "❌ An error occurred while processing the PDF."
            )

            st.exception(e)

            st.stop()


        # ====================================================
        # CHECK RESULT
        # ====================================================

        if df is None or df.empty:

            st.error(
                "❌ No transaction data was found in this PDF."
            )

            st.warning(
                "The PDF may use a different table format. "
                "We can add a bank-specific parser later."
            )

            st.stop()


        # ====================================================
        # SUCCESS
        # ====================================================

        st.success(
            f"🎉 Successfully extracted "
            f"{len(df)} transactions!"
        )


        # ====================================================
        # SUMMARY
        # ====================================================

        st.subheader("📊 Statement Summary")

        s1, s2, s3 = st.columns(3)

        with s1:

            st.metric(
                "Transactions",
                len(df)
            )

        with s2:

            st.metric(
                "Columns",
                len(df.columns)
            )

        with s3:

            st.metric(
                "PDF Size",
                f"{file_size_kb} KB"
            )


        # ====================================================
        # DATA PREVIEW
        # ====================================================

        st.subheader("🔍 Transaction Preview")

        st.dataframe(
            df,
            use_container_width=True,
            height=450
        )


        # ====================================================
        # DOWNLOAD SECTION
        # ====================================================

        st.subheader("📥 Download Converted File")


        try:

            csv_data = export_csv(df)

            excel_data = export_excel(df)

        except Exception as e:

            st.error(
                "Could not create the download files."
            )

            st.exception(e)

            st.stop()


        download1, download2 = st.columns(2)


        with download1:

            st.download_button(
                label="⬇️ Download CSV",
                data=csv_data,
                file_name="bank_statement.csv",
                mime="text/csv",
                use_container_width=True
            )


        with download2:

            st.download_button(
                label="📗 Download Excel",
                data=excel_data,
                file_name="bank_statement.xlsx",
                mime=(
                    "application/"
                    "vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),
                use_container_width=True
            )


# ============================================================
# PRIVACY NOTICE
# ============================================================

st.divider()

st.info(
    "🔒 Privacy: The uploaded PDF is used only for "
    "processing and conversion in this application."
)


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "🏦 BankFlow • Bank Statement PDF Converter • "
    "Convert • Clean • Download"
)