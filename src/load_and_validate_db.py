#!/usr/bin/env python3
"""
Load normalized Star Schema CSVs into SQLite for local relational validation,
verify constraints, indexes, and referential integrity, and execute all
analytical queries from sql/analytical_queries.sql.

For PostgreSQL deployment, apply sql/star_schema_ddl.sql directly via psql.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import pandas as pd


def split_sql_statements(sql_text: str) -> list[str]:
    """Split SQL script into executable statements, stripping standalone comment blocks."""
    statements = []
    current = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(current).strip().rstrip(";")
            if stmt:
                statements.append(stmt)
            current = []
    if current:
        stmt = "\n".join(current).strip().rstrip(";")
        if stmt:
            statements.append(stmt)
    return statements


def load_into_sqlite(
    repo_root: Path,
    db_path: Path,
    processed_dir: Path | None = None,
) -> dict:
    """Create schema via sqlite_schema_ddl.sql, load processed CSVs, validate, and query."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    ddl_sql = (repo_root / "sql" / "sqlite_schema_ddl.sql").read_text(encoding="utf-8")
    queries_sql = (repo_root / "sql" / "analytical_queries.sql").read_text(encoding="utf-8")
    if processed_dir is None:
        processed_dir = repo_root / "data" / "processed"

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(ddl_sql)
        conn.execute("PRAGMA foreign_keys = ON;")

        table_files = [
            ("dim_date", "dim_date.csv"),
            ("dim_product", "dim_product.csv"),
            ("dim_store", "dim_store.csv"),
            ("dim_supplier", "dim_supplier.csv"),
            ("fact_inventory", "fact_inventory.csv"),
        ]
        for table, fname in table_files:
            df = pd.read_csv(processed_dir / fname)
            df.to_sql(table, conn, if_exists="append", index=False)

        # Verify table row counts
        counts = {
            table: int(conn.execute(f"SELECT COUNT(*) FROM {table};").fetchone()[0])
            for table, _ in table_files
        }

        # Verify 13 custom B-tree indexes
        indexes = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%' ORDER BY name;"
            ).fetchall()
        ]

        # Verify foreign-key integrity
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()

        # Verify join integrity across all 4 dimensions
        joined_count = int(
            conn.execute(
                """
                SELECT COUNT(*)
                FROM fact_inventory f
                JOIN dim_date d ON f.date_key = d.date_key
                JOIN dim_product p ON f.product_key = p.product_key
                JOIN dim_store s ON f.store_key = s.store_key
                JOIN dim_supplier sup ON f.supplier_key = sup.supplier_key;
                """
            ).fetchone()[0]
        )

        # Execute analytical queries
        query_outputs = []
        for idx, stmt in enumerate(split_sql_statements(queries_sql), start=1):
            cur = conn.execute(stmt)
            cols = [desc[0] for desc in cur.description]
            rows = cur.fetchall()
            df_res = pd.DataFrame(rows, columns=cols)
            query_outputs.append(
                {
                    "query_number": idx,
                    "row_count": len(df_res),
                    "columns": cols,
                    "rows": df_res.to_dict(orient="records"),
                }
            )

        return {
            "engine": f"SQLite {sqlite3.sqlite_version}",
            "table_counts": counts,
            "custom_index_count": len(indexes),
            "custom_indexes": indexes,
            "foreign_key_violations": len(fk_violations),
            "full_star_join_row_count": joined_count,
            "analytical_queries": query_outputs,
        }
    finally:
        conn.close()


def write_validation_report(results: dict, output_dir: Path) -> None:
    """Persist JSON and Markdown validation reports with query output tables."""
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "query_results.json", "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)

    lines = [
        "# Star Schema Database Validation & Analytical Query Results",
        "",
        f"- **Validation Engine:** {results['engine']}",
        f"- **Custom B-Tree Indexes Verified:** {results['custom_index_count']} (`{', '.join(results['custom_indexes'])}`)",
        f"- **Foreign Key Violations (`PRAGMA foreign_key_check`):** {results['foreign_key_violations']}",
        f"- **Full 5-Table Star Join Row Count:** {results['full_star_join_row_count']}",
        "",
        "## Table Row Counts",
        "",
        "| Table | Verified Row Count |",
        "|---|---:|",
    ]
    for tbl, cnt in results["table_counts"].items():
        lines.append(f"| `{tbl}` | {cnt} |")

    for q in results["analytical_queries"]:
        lines.append("")
        lines.append(f"## Analytical Query {q['query_number']} ({q['row_count']} rows)")
        lines.append("")
        if q["rows"]:
            df_q = pd.DataFrame(q["rows"])
            lines.append(df_q.to_markdown(index=False))

    (output_dir / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Load and validate Retail Inventory Star Schema.")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=repo_root / "results" / "retail_inventory.db",
        help="Path to SQLite database for local validation.",
    )
    parser.add_argument(
        "--processed-dir",
        type=Path,
        default=repo_root / "data" / "processed",
        help="Directory containing processed dimension and fact CSVs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=repo_root / "results",
        help="Directory to write query_results.json and validation_report.md.",
    )
    args = parser.parse_args()

    results = load_into_sqlite(repo_root, args.db_path, processed_dir=args.processed_dir)
    write_validation_report(results, args.output_dir)

    print("=== STAR SCHEMA DATABASE VALIDATION ===")
    print("Engine:", results["engine"])
    print("Table Counts:", results["table_counts"])
    print("Custom Indexes Verified:", results["custom_index_count"])
    print("FK Violations:", results["foreign_key_violations"])
    print("Full Star Join Row Count:", results["full_star_join_row_count"])
    for q in results["analytical_queries"]:
        print(f"\n--- Query {q['query_number']} ({q['row_count']} rows) ---")
        print(pd.DataFrame(q["rows"]).to_string(index=False))


if __name__ == "__main__":
    main()
