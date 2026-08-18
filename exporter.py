import pandas as pd
from io import BytesIO


def export_csv(df):

    return df.to_csv(
        index=False
    ).encode("utf-8")


def export_excel(df):

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            index=False,
            sheet_name="Bank Statement"
        )

    output.seek(0)

    return output.getvalue()