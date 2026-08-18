import pandas as pd
import math


# ============================================================
# SAFE VALUE CLEANER
# ============================================================

def clean_value(value):

    # None
    if value is None:
        return ""

    # Pandas Series / DataFrame
    if isinstance(value, (pd.Series, pd.DataFrame)):
        return " ".join(
            str(x).strip()
            for x in value.astype(str).values.flatten()
            if str(x).strip() not in ["", "nan", "None"]
        )

    # List / tuple
    if isinstance(value, (list, tuple)):
        return " ".join(
            str(x).strip()
            for x in value
            if str(x).strip() not in ["", "nan", "None"]
        )

    # Float NaN
    if isinstance(value, float):
        if math.isnan(value):
            return ""

    # Pandas NA
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass

    # Normal value
    return str(value).strip()


# ============================================================
# MAKE COLUMN NAMES UNIQUE
# ============================================================

def make_unique_columns(columns):

    result = []

    counter = {}

    for column in columns:

        column = str(column).strip()

        if column == "" or column.lower() == "none":
            column = "Column"

        if column in counter:

            counter[column] += 1

            new_name = f"{column}_{counter[column]}"

        else:

            counter[column] = 0

            new_name = column

        result.append(new_name)

    return result


# ============================================================
# CLEAN DATAFRAME
# ============================================================

def clean_dataframe(df):

    # --------------------------------------------------------
    # Empty dataframe
    # --------------------------------------------------------

    if df is None:
        return pd.DataFrame()

    if not isinstance(df, pd.DataFrame):
        df = pd.DataFrame(df)

    if df.empty:
        return pd.DataFrame()


    # --------------------------------------------------------
    # Copy dataframe
    # --------------------------------------------------------

    df = df.copy()


    # --------------------------------------------------------
    # Clean column names
    # --------------------------------------------------------

    df.columns = make_unique_columns(
        df.columns
    )


    # --------------------------------------------------------
    # Clean each column safely
    # --------------------------------------------------------

    for column_index in range(
        df.shape[1]
    ):

        df.iloc[:, column_index] = (
            df.iloc[:, column_index]
            .map(clean_value)
        )


    # --------------------------------------------------------
    # Remove completely empty columns
    # --------------------------------------------------------

    columns_to_keep = []

    for column_index in range(
        df.shape[1]
    ):

        column = df.iloc[:, column_index]

        has_data = column.astype(str).str.strip().ne("").any()

        if has_data:

            columns_to_keep.append(
                column_index
            )


    df = df.iloc[
        :,
        columns_to_keep
    ]


    # --------------------------------------------------------
    # Remove completely empty rows
    # --------------------------------------------------------

    if not df.empty:

        row_has_data = (
            df.astype(str)
            .apply(
                lambda row:
                row.str.strip().ne("").any(),
                axis=1
            )
        )

        df = df.loc[
            row_has_data
        ]


    # --------------------------------------------------------
    # Remove duplicate rows
    # --------------------------------------------------------

    df = df.drop_duplicates()


    # --------------------------------------------------------
    # Reset index
    # --------------------------------------------------------

    df = df.reset_index(
        drop=True
    )


    return df