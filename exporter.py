import io

import pandas as pd

from openpyxl import load_workbook

from openpyxl.styles import (
    Alignment,
    Font,
    PatternFill,
    Border,
    Side
)

from openpyxl.utils import get_column_letter
import shutil
import pytesseract

tesseract_path = shutil.which("tesseract")

if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path


# ============================================================
# TRANSACTION TYPES
# ============================================================

PAYMENT_TYPES = {

    "Money Transfer",
    "Raast Payment",
    "Bank Transfer",
    "Cash Withdrawal",
    "Bill Payment",
    "Bundles",
    "Insurance",

}


RECEIPT_TYPES = {

    "Cash Deposit",

}


# ============================================================
# PREPARE EXPORT DATA
# ============================================================

def prepare_export_dataframe(df):

    export_df = df.copy()


    # --------------------------------------------------------
    # Create separate columns
    # --------------------------------------------------------

    export_df["Receipts"] = ""

    export_df["Payments"] = ""


    # --------------------------------------------------------
    # Classification
    # --------------------------------------------------------

    for index, row in export_df.iterrows():

        transaction_type = str(
            row.get(
                "Transaction Type",
                ""
            )
        ).strip()


        amount = row.get(
            "Amount",
            ""
        )


        # ----------------------------------------------------
        # RECEIPT
        # ----------------------------------------------------

        if transaction_type in RECEIPT_TYPES:

            export_df.at[
                index,
                "Receipts"
            ] = amount


        # ----------------------------------------------------
        # PAYMENT
        # ----------------------------------------------------

        elif transaction_type in PAYMENT_TYPES:

            export_df.at[
                index,
                "Payments"
            ] = amount


    # ========================================================
    # REMOVE ORIGINAL AMOUNT
    # ========================================================

    if "Amount" in export_df.columns:

        export_df = export_df.drop(
            columns=[
                "Amount"
            ]
        )


    # ========================================================
    # FINAL COLUMN ORDER
    # ========================================================

    desired_columns = [

        "Date",

        "Transaction Type",

        "Description",

        "Receipts",

        "Payments",

        "Balance After",

        "Transaction ID",

        "Additional Data",

    ]


    final_columns = [

        column

        for column in desired_columns

        if column in export_df.columns

    ]


    export_df = export_df[
        final_columns
    ]


    return export_df


# ============================================================
# EXPORT CSV
# ============================================================

def export_csv(df):

    export_df = prepare_export_dataframe(
        df
    )


    return export_df.to_csv(
        index=False
    ).encode(
        "utf-8-sig"
    )


# ============================================================
# EXPORT EXCEL
# ============================================================

def export_excel(df):

    export_df = prepare_export_dataframe(
        df
    )


    # ========================================================
    # CREATE EXCEL
    # ========================================================

    output = io.BytesIO()


    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        export_df.to_excel(
            writer,
            index=False,
            sheet_name="Transactions"
        )


    output.seek(0)


    # ========================================================
    # LOAD WORKBOOK
    # ========================================================

    workbook = load_workbook(
        output
    )


    worksheet = workbook[
        "Transactions"
    ]


    # ========================================================
    # COLORS
    # ========================================================

    green_fill = PatternFill(
        fill_type="solid",
        fgColor="C6EFCE"
    )


    green_font = Font(
        color="006100",
        bold=True
    )


    red_fill = PatternFill(
        fill_type="solid",
        fgColor="FFC7CE"
    )


    red_font = Font(
        color="9C0006",
        bold=True
    )


    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )


    header_font = Font(
        color="FFFFFF",
        bold=True
    )


    # ========================================================
    # BORDER
    # ========================================================

    thin_border = Border(

        left=Side(
            style="thin",
            color="D9E1F2"
        ),

        right=Side(
            style="thin",
            color="D9E1F2"
        ),

        top=Side(
            style="thin",
            color="D9E1F2"
        ),

        bottom=Side(
            style="thin",
            color="D9E1F2"
        )

    )


    # ========================================================
    # HEADER
    # ========================================================

    for cell in worksheet[1]:

        cell.fill = header_fill

        cell.font = header_font

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

        cell.border = thin_border


    worksheet.row_dimensions[
        1
    ].height = 30


    # ========================================================
    # FIND COLUMNS
    # ========================================================

    receipt_column = None

    payment_column = None


    for cell in worksheet[1]:

        if cell.value == "Receipts":

            receipt_column = cell.column


        if cell.value == "Payments":

            payment_column = cell.column


    # ========================================================
    # DATA FORMATTING
    # ========================================================

    for row in worksheet.iter_rows(
        min_row=2
    ):

        for cell in row:

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True
            )

            cell.border = thin_border


        # ----------------------------------------------------
        # RECEIPT = GREEN
        # ----------------------------------------------------

        if receipt_column:

            cell = row[
                receipt_column - 1
            ]


            if (
                cell.value is not None
                and
                str(cell.value).strip() != ""
            ):

                cell.fill = green_fill

                cell.font = green_font


        # ----------------------------------------------------
        # PAYMENT = RED
        # ----------------------------------------------------

        if payment_column:

            cell = row[
                payment_column - 1
            ]


            if (
                cell.value is not None
                and
                str(cell.value).strip() != ""
            ):

                cell.fill = red_fill

                cell.font = red_font


    # ========================================================
    # COLUMN WIDTH
    # ========================================================

    for column_cells in worksheet.columns:

        column_letter = get_column_letter(
            column_cells[0].column
        )


        max_length = 0


        for cell in column_cells:

            if cell.value is not None:

                value_length = len(
                    str(cell.value)
                )


                if value_length > max_length:

                    max_length = value_length


        # ----------------------------------------------------
        # Description
        # ----------------------------------------------------

        if column_letter == "C":

            width = min(
                max(
                    max_length + 2,
                    25
                ),
                60
            )


        # ----------------------------------------------------
        # Receipts / Payments
        # ----------------------------------------------------

        elif column_letter in [
            "D",
            "E"
        ]:

            width = 18


        # ----------------------------------------------------
        # Additional Data
        # ----------------------------------------------------

        elif column_letter == "H":

            width = 50


        # ----------------------------------------------------
        # Other columns
        # ----------------------------------------------------

        else:

            width = min(
                max(
                    max_length + 2,
                    12
                ),
                30
            )


        worksheet.column_dimensions[
            column_letter
        ].width = width


    # ========================================================
    # AUTO ROW HEIGHT
    # ========================================================

    for row_number in range(
        2,
        worksheet.max_row + 1
    ):

        max_lines = 1


        for cell in worksheet[
            row_number
        ]:

            if cell.value is None:

                continue


            text = str(
                cell.value
            )


            column_width = (
                worksheet
                .column_dimensions[
                    get_column_letter(
                        cell.column
                    )
                ].width
            )


            if not column_width:

                column_width = 15


            # Count explicit line breaks

            explicit_lines = (
                text.count("\n") + 1
            )


            # Estimate wrapped lines

            wrapped_lines = max(
                1,
                int(
                    len(text)
                    /
                    max(
                        1,
                        int(column_width)
                    )
                ) + 1
            )


            lines = max(
                explicit_lines,
                wrapped_lines
            )


            max_lines = max(
                max_lines,
                lines
            )


        # ----------------------------------------------------
        # Maximum 150 height
        # ----------------------------------------------------

        worksheet.row_dimensions[
            row_number
        ].height = min(
            max(
                20,
                max_lines * 15
            ),
            150
        )


    # ========================================================
    # FREEZE HEADER
    # ========================================================

    worksheet.freeze_panes = "A2"


    # ========================================================
    # FILTER
    # ========================================================

    worksheet.auto_filter.ref = (
        worksheet.dimensions
    )


    # ========================================================
    # SAVE
    # ========================================================

    final_output = io.BytesIO()


    workbook.save(
        final_output
    )


    final_output.seek(0)


    return final_output.getvalue()
