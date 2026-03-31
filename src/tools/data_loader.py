from __future__ import annotations

from io import BytesIO

import pandas as pd
from pandas.errors import EmptyDataError, ParserError


class DataLoadingError(ValueError):
    """Base error for invalid or unreadable uploaded data."""


class UnsupportedInputError(DataLoadingError):
    """Raised when the uploaded file is not supported by the MVP."""


class EmptyDatasetError(DataLoadingError):
    """Raised when the uploaded CSV has no usable tabular data."""


class MalformedCSVError(DataLoadingError):
    """Raised when the uploaded bytes cannot be parsed as a CSV."""


def load_csv_bytes(file_bytes: bytes, file_name: str | None = None) -> pd.DataFrame:
    """Load one uploaded CSV into a dataframe with clear MVP-friendly errors."""

    if file_name and not file_name.lower().endswith(".csv"):
        raise UnsupportedInputError("Only CSV uploads are supported in the MVP.")

    if not file_bytes:
        raise EmptyDatasetError("The uploaded CSV is empty.")

    try:
        dataframe = pd.read_csv(
            BytesIO(file_bytes),
            encoding="utf-8",
            on_bad_lines="error",
        )
    except UnicodeDecodeError as exc:
        raise DataLoadingError("The uploaded file could not be decoded as a UTF-8 CSV.") from exc
    except EmptyDataError as exc:
        raise EmptyDatasetError("The uploaded CSV is empty.") from exc
    except ParserError as exc:
        raise MalformedCSVError("The uploaded CSV is malformed and could not be parsed.") from exc
    except Exception as exc:  # pragma: no cover - defensive fallback
        raise DataLoadingError("The uploaded file could not be read as a CSV.") from exc

    if dataframe.columns.empty:
        raise UnsupportedInputError("The uploaded CSV does not contain any columns.")

    if dataframe.empty:
        raise EmptyDatasetError("The uploaded CSV has no data rows to analyze.")

    return dataframe
