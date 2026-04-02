from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import gettempdir
from uuid import uuid4

import duckdb
import pandas as pd


IDENTIFIER_RE = re.compile(r"[^a-zA-Z0-9_]+")
FORBIDDEN_SQL_PATTERNS = [
    r"\binsert\b",
    r"\bupdate\b",
    r"\bdelete\b",
    r"\bdrop\b",
    r"\balter\b",
    r"\bcreate\b",
    r"\breplace\b",
    r"\btruncate\b",
    r"\bcopy\b",
    r"\battach\b",
    r"\bdetach\b",
    r"\bpragma\b",
    r"\bcall\b",
    r"\bexport\b",
    r"\bimport\b",
    r"\bmerge\b",
    r"\btransaction\b",
]


class DuckDBWorkspaceError(RuntimeError):
    """Base error for DuckDB workspace failures."""


class DuckDBSQLValidationError(DuckDBWorkspaceError):
    """Raised when SQL fails read-only validation."""


@dataclass(frozen=True)
class DuckDBWorkspaceInfo:
    database_path: str
    source_table_name: str
    working_table_name: str
    working_table_version: int


@dataclass(frozen=True)
class DuckDBTransformationPreview:
    sql: str
    source_table_name: str
    candidate_table_name: str
    source_row_count: int
    result_row_count: int
    result_columns: list[str]


@dataclass(frozen=True)
class DuckDBTransformationResult:
    sql: str
    source_table_name: str
    working_table_name: str
    working_table_version: int
    row_count: int
    columns: list[str]


class DuckDBWorkspace:
    def __init__(self, *, database_path: str) -> None:
        self.database_path = database_path
        self._connection = duckdb.connect(database=database_path)

    def close(self) -> None:
        self._connection.close()

    def initialize_from_dataframe(
        self,
        dataframe: pd.DataFrame,
        *,
        file_name: str | None,
    ) -> DuckDBWorkspaceInfo:
        source_table_name = self._build_table_name(file_name or "source_dataset", suffix="source")
        working_table_name = self._build_table_name(file_name or "working_dataset", suffix="working_v1")

        self._connection.register("uploaded_dataset", dataframe)
        self._connection.execute(f'DROP TABLE IF EXISTS "{source_table_name}"')
        self._connection.execute(f'DROP TABLE IF EXISTS "{working_table_name}"')
        self._connection.execute(
            f'CREATE TABLE "{source_table_name}" AS SELECT * FROM uploaded_dataset'
        )
        self._connection.execute(
            f'CREATE TABLE "{working_table_name}" AS SELECT * FROM "{source_table_name}"'
        )
        self._connection.unregister("uploaded_dataset")

        return DuckDBWorkspaceInfo(
            database_path=self.database_path,
            source_table_name=source_table_name,
            working_table_name=working_table_name,
            working_table_version=1,
        )

    def preview_working_table_transformation(
        self,
        sql: str,
        *,
        source_table_name: str,
        current_working_version: int,
        allowed_table_names: list[str],
    ) -> DuckDBTransformationPreview:
        validated_sql = self.validate_read_only_sql(sql, allowed_table_names=allowed_table_names)
        source_row_count = self.count_rows(source_table_name)
        result_frame = self.execute_read_only_sql(
            f"SELECT * FROM ({validated_sql}) AS transformation_preview LIMIT 1"
        )
        result_row_count = self.count_query_rows(validated_sql)
        candidate_table_name = self._next_working_table_name(
            source_table_name,
            current_working_version + 1,
        )
        return DuckDBTransformationPreview(
            sql=validated_sql,
            source_table_name=source_table_name,
            candidate_table_name=candidate_table_name,
            source_row_count=source_row_count,
            result_row_count=result_row_count,
            result_columns=[str(column) for column in result_frame.columns],
        )

    def apply_working_table_transformation(
        self,
        sql: str,
        *,
        source_table_name: str,
        current_working_version: int,
        allowed_table_names: list[str],
    ) -> DuckDBTransformationResult:
        preview = self.preview_working_table_transformation(
            sql,
            source_table_name=source_table_name,
            current_working_version=current_working_version,
            allowed_table_names=allowed_table_names,
        )
        self._connection.execute(
            f'CREATE TABLE "{preview.candidate_table_name}" AS {preview.sql}'
        )
        return DuckDBTransformationResult(
            sql=preview.sql,
            source_table_name=preview.source_table_name,
            working_table_name=preview.candidate_table_name,
            working_table_version=current_working_version + 1,
            row_count=preview.result_row_count,
            columns=preview.result_columns,
        )

    def list_tables(self) -> list[str]:
        rows = self._connection.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'main'
            ORDER BY table_name
            """
        ).fetchall()
        return [str(row[0]) for row in rows]

    def inspect_schema(self, table_name: str) -> list[dict[str, object]]:
        relation = self._connection.execute(f'DESCRIBE "{table_name}"').fetchdf()
        return relation.to_dict(orient="records")

    def get_table_columns(self, table_name: str) -> list[str]:
        return [str(row["column_name"]) for row in self.inspect_schema(table_name)]

    def preview_rows(self, table_name: str, *, limit: int = 10) -> pd.DataFrame:
        safe_limit = max(1, min(limit, 50))
        return self._connection.execute(
            f'SELECT * FROM "{table_name}" LIMIT {safe_limit}'
        ).fetchdf()

    def count_rows(self, table_name: str) -> int:
        frame = self._connection.execute(
            f'SELECT COUNT(*) AS row_count FROM "{table_name}"'
        ).fetchdf()
        return int(frame["row_count"].iloc[0]) if not frame.empty else 0

    def count_query_rows(self, sql: str) -> int:
        frame = self._connection.execute(
            f"SELECT COUNT(*) AS row_count FROM ({sql}) AS counted_query"
        ).fetchdf()
        return int(frame["row_count"].iloc[0]) if not frame.empty else 0

    def validate_read_only_sql(self, sql: str, *, allowed_table_names: list[str]) -> str:
        normalized = sql.strip()
        if not normalized:
            raise DuckDBSQLValidationError("SQL cannot be empty.")

        statement = normalized[:-1].strip() if normalized.endswith(";") else normalized
        if ";" in statement:
            raise DuckDBSQLValidationError("Only one SQL statement is allowed per tool call.")

        lowered = statement.lower()
        if not (lowered.startswith("select") or lowered.startswith("with")):
            raise DuckDBSQLValidationError("Only read-only SELECT or WITH queries are allowed for the analysis agent.")

        for pattern in FORBIDDEN_SQL_PATTERNS:
            if re.search(pattern, lowered):
                raise DuckDBSQLValidationError("Destructive or unsupported SQL was blocked by the read-only guardrail.")

        if allowed_table_names:
            referenced_tables = set(re.findall(r"(?:from|join)\s+([a-zA-Z_][a-zA-Z0-9_]*)", lowered))
            unknown_tables = referenced_tables.difference({name.lower() for name in allowed_table_names})
            if unknown_tables:
                raise DuckDBSQLValidationError(
                    f"SQL referenced unsupported tables: {sorted(unknown_tables)}."
                )

        return statement

    def execute_read_only_sql(self, sql: str) -> pd.DataFrame:
        return self._connection.execute(sql).fetchdf()

    def validate_query_compiles(self, sql: str) -> None:
        self._connection.execute(
            f"SELECT * FROM ({sql}) AS validated_query LIMIT 0"
        ).fetchdf()

    @staticmethod
    def create_default() -> "DuckDBWorkspace":
        database_path = str(Path(gettempdir()) / f"decai_{uuid4().hex}.duckdb")
        return DuckDBWorkspace(database_path=database_path)

    @staticmethod
    def _build_table_name(file_name: str, *, suffix: str) -> str:
        stem = Path(file_name).stem.lower()
        normalized = IDENTIFIER_RE.sub("_", stem).strip("_") or "dataset"
        return f"{normalized}_{suffix}"

    @staticmethod
    def _next_working_table_name(current_working_table_name: str, next_version: int) -> str:
        if "_working_v" in current_working_table_name:
            prefix, _, _ = current_working_table_name.rpartition("_working_v")
            return f"{prefix}_working_v{next_version}"
        return f"{current_working_table_name}_working_v{next_version}"
