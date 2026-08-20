import io
import re

import fitz
import pandas as pd
import pytesseract
from PIL import Image


# ============================================================
# TESSERACT CONFIGURATION
# ============================================================

pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


# ============================================================
# TRANSACTION TYPES
# ============================================================

TRANSACTION_TYPES = [

    "Money Transfer",
    "Raast Payment",
    "Bank Transfer",
    "Cash Withdrawal",
    "Cash Deposit",
    "Bill Payment",
    "Bundles",
    "Insurance",

]


# ============================================================
# DATE PATTERN
# ============================================================

DATE_PATTERN = re.compile(
    r"['‘`\"]?"
    r"([A-Za-z]{3})"
    r"\s*"
    r"(\d{1,2})"
    r"\s*[,./-]\s*"
    r"(\d{4})",
    re.IGNORECASE
)


# ============================================================
# MONEY PATTERN
# ============================================================

MONEY_PATTERN = re.compile(
    r"\(?"
    r"\d[\d,]*\.\d{2}"
    r"\)?"
)


# ============================================================
# PDF -> OCR TEXT
# ============================================================

def pdf_to_text(uploaded_file):

    pdf_bytes = uploaded_file.getvalue()

    document = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    pages_text = []

    for page in document:

        pix = page.get_pixmap(
            matrix=fitz.Matrix(2.5, 2.5),
            alpha=False
        )

        image = Image.open(
            io.BytesIO(
                pix.tobytes("png")
            )
        )

        text = pytesseract.image_to_string(
            image,
            config="--psm 6"
        )

        pages_text.append(text)

    document.close()

    return "\n".join(pages_text)


# ============================================================
# NORMALIZE OCR LINE
# ============================================================

def normalize_line(line):

    if not line:
        return ""

    line = line.replace(
        "\t",
        " "
    )

    line = re.sub(
        r"\s+",
        " ",
        line
    )

    return line.strip()


# ============================================================
# FIND TRANSACTION TYPE
# ============================================================

def find_transaction_type(line):

    lower_line = line.lower()

    for transaction_type in TRANSACTION_TYPES:

        if transaction_type.lower() in lower_line:

            return transaction_type

    return None


# ============================================================
# CLEAN MONEY
# ============================================================

def clean_money(value):

    if not value:

        return ""

    return (
        value
        .replace(",", "")
        .replace("(", "")
        .replace(")", "")
        .strip()
    )


# ============================================================
# EXTRACT TRANSACTION ID
# ============================================================

def extract_transaction_id(text):

    numbers = re.findall(
        r"\b\d{8,15}\b",
        text
    )

    if numbers:

        return numbers[0]

    return ""


# ============================================================
# REMOVE MONEY FROM TEXT
# ============================================================

def remove_money(text):

    return MONEY_PATTERN.sub(
        "",
        text
    )


# ============================================================
# CLEAN DESCRIPTION
# ============================================================

def clean_description(text):

    text = remove_money(
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    text = text.strip(
        " -:."
    )

    return text.strip()


# ============================================================
# PARSE MONEY VALUES
# ============================================================

def parse_money_values(text):

    values = MONEY_PATTERN.findall(
        text
    )

    cleaned_values = [

        clean_money(value)

        for value in values

    ]

    return values, cleaned_values


# ============================================================
# PARSE EASYPaisa TRANSACTIONS
# ============================================================

def parse_easypaisa_transactions(text):

    lines = text.splitlines()

    records = []

    current = None

    extra_lines = []


    # ========================================================
    # SAVE CURRENT TRANSACTION
    # ========================================================

    def save_current():

        nonlocal current
        nonlocal extra_lines

        if current is None:

            return

        # ----------------------------------------------------
        # Additional OCR data
        # ----------------------------------------------------

        additional_data = []

        for item in extra_lines:

            item = normalize_line(
                item
            )

            if not item:
                continue

            # Don't duplicate transaction ID
            transaction_id = current.get(
                "Transaction ID",
                ""
            )

            if (
                transaction_id
                and transaction_id in item
            ):
                continue

            additional_data.append(
                item
            )


        current[
            "Additional Data"
        ] = " | ".join(
            additional_data
        )


        records.append(
            current
        )


        current = None
        extra_lines = []


    # ========================================================
    # PROCESS OCR LINES
    # ========================================================

    for raw_line in lines:

        line = normalize_line(
            raw_line
        )

        if not line:

            continue


        upper_line = line.upper()


        # ====================================================
        # IGNORE COMMON HEADERS
        # ====================================================

        ignored_headers = [

            "STATEMENT OF ACCOUNT",
            "ACCOUNT HOLDER NAME",
            "ACCOUNT NUMBER",
            "DATE ISSUED",
            "THIS IS A SYSTEM GENERATED",
            "CURRENCY",
        ]


        if any(
            header in upper_line
            for header in ignored_headers
        ):

            continue


        if line.lower().startswith(
            "from:"
        ):

            continue


        # ====================================================
        # FIND DATE
        # ====================================================

        date_match = DATE_PATTERN.search(
            line
        )


        # ====================================================
        # FIND TRANSACTION TYPE
        # ====================================================

        transaction_type = find_transaction_type(
            line
        )


        # ====================================================
        # NEW TRANSACTION
        #
        # We use DATE + TRANSACTION TYPE
        # as the transaction boundary.
        # ====================================================

        if date_match and transaction_type:

            # Save previous transaction
            save_current()


            # ------------------------------------------------
            # DATE
            # ------------------------------------------------

            month = date_match.group(
                1
            ).title()

            day = date_match.group(
                2
            )

            year = date_match.group(
                3
            )


            date = (
                f"{day} "
                f"{month} "
                f"{year}"
            )


            # ------------------------------------------------
            # TEXT AFTER DATE
            # ------------------------------------------------

            remaining = line[
                date_match.end():
            ].strip()


            # ------------------------------------------------
            # REMOVE TRANSACTION TYPE
            # ------------------------------------------------

            remaining = re.sub(

                re.escape(
                    transaction_type
                ),

                "",

                remaining,

                count=1,

                flags=re.IGNORECASE

            ).strip()


            # ------------------------------------------------
            # REMOVE SEPARATORS
            # ------------------------------------------------

            remaining = re.sub(
                r"^[\-:|]+",
                "",
                remaining
            ).strip()


            # =================================================
            # MONEY VALUES
            # =================================================

            original_money_values, money_values = (
                parse_money_values(
                    remaining
                )
            )


            amount = ""

            balance = ""


            # =================================================
            # DETERMINE AMOUNT / BALANCE
            # =================================================

            if len(money_values) >= 2:

                # Last value = balance
                balance = money_values[-1]


                # Previous value = amount
                amount = money_values[-2]


            elif len(money_values) == 1:

                amount = money_values[0]


            # =================================================
            # DESCRIPTION
            # =================================================

            description = clean_description(
                remaining
            )


            # =================================================
            # TRANSACTION ID
            # =================================================

            transaction_id = extract_transaction_id(
                remaining
            )


            # =================================================
            # REMOVE TRANSACTION ID FROM DESCRIPTION
            # =================================================

            if transaction_id:

                description = description.replace(
                    transaction_id,
                    ""
                ).strip()


            # =================================================
            # CREATE RECORD
            # =================================================

            current = {

                "Date":
                    date,

                "Transaction Type":
                    transaction_type,

                "Description":
                    description,

                "Amount":
                    amount,

                "Balance After":
                    balance,

                "Transaction ID":
                    transaction_id,

                "Additional Data":
                    ""

            }


            # =================================================
            # IMPORTANT:
            # Preserve useful raw transaction data
            # =================================================

            extra_lines = []


            continue


        # ====================================================
        # CURRENT TRANSACTION EXISTS
        # ====================================================

        if current is not None:


            # =================================================
            # TRANSACTION ID
            # =================================================

            transaction_id = extract_transaction_id(
                line
            )


            if (
                not current["Transaction ID"]
                and transaction_id
            ):

                current[
                    "Transaction ID"
                ] = transaction_id

                continue


            # =================================================
            # EXTRA TRANSACTION DATA
            # =================================================

            # Don't throw away OCR text.
            # Save it for Additional Data.

            extra_lines.append(
                line
            )


    # ========================================================
    # SAVE LAST TRANSACTION
    # ========================================================

    save_current()


    # ========================================================
    # NO RECORDS
    # ========================================================

    if not records:

        return pd.DataFrame()


    # ========================================================
    # DATAFRAME
    # ========================================================

    df = pd.DataFrame(
        records
    )


    # ========================================================
    # REMOVE COMPLETELY EMPTY DESCRIPTIONS
    # ========================================================

    if "Description" in df.columns:

        df = df[
            df["Description"]
            .astype(str)
            .str.strip()
            .ne("")
        ]


    # ========================================================
    # RESET INDEX
    # ========================================================

    df = df.reset_index(
        drop=True
    )


    return df


# ============================================================
# MAIN EXTRACTION
# ============================================================

def extract_transactions(uploaded_file):

    text = pdf_to_text(
        uploaded_file
    )


    if not text.strip():

        return pd.DataFrame()


    df = parse_easypaisa_transactions(
        text
    )


    return df


   
