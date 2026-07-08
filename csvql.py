#!/usr/bin/env python3
"""csvql - Query CSV files with SQL-like syntax."""

import csv
import json
import os
import re
import sqlite3
import sys
import argparse


def load_csv_to_sqlite(conn, filepath, alias=None):
    """Load a CSV file into a SQLite table."""
    if not os.path.isfile(filepath):
        print(f"Error: file not found: {filepath}", file=sys.stderr)
        sys.exit(1)

    table_name = alias or os.path.splitext(os.path.basename(filepath))[0]
    # Sanitize table name
    table_name = re.sub(r"[^a-zA-Z0-9_]", "_", table_name)

    with open(filepath, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        headers = next(reader)
        headers = [re.sub(r"[^a-zA-Z0-9_]", "_", h.strip()) for h in headers]

        # Detect types from first row
        first_row = next(reader, None)
        col_types = []
        if first_row:
            for val in first_row:
                try:
                    int(val)
                    col_types.append("INTEGER")
                except ValueError:
                    try:
                        float(val)
                        col_types.append("REAL")
                    except ValueError:
                        col_types.append("TEXT")
        else:
            col_types = ["TEXT"] * len(headers)

        # Create table
        col_defs = ", ".join(
            f'"{h}" {t}' for h, t in zip(headers, col_types)
        )
        conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        conn.execute(f'CREATE TABLE "{table_name}" ({col_defs})')

        # Insert first row if exists
        placeholders = ", ".join(["?"] * len(headers))
        if first_row:
            conn.execute(
                f'INSERT INTO "{table_name}" VALUES ({placeholders})',
                _convert_row(first_row, col_types),
            )

        # Insert remaining rows
        for row in reader:
            if len(row) == len(headers):
                conn.execute(
                    f'INSERT INTO "{table_name}" VALUES ({placeholders})',
                    _convert_row(row, col_types),
                )

    return table_name, headers


def _convert_row(row, col_types):
    """Convert row values to detected types."""
    converted = []
    for val, typ in zip(row, col_types):
        if val == "" or val is None:
            converted.append(None)
        elif typ == "INTEGER":
            converted.append(int(val))
        elif typ == "REAL":
            converted.append(float(val))
        else:
            converted.append(val)
    return converted


def extract_tables_from_query(query):
    """Extract CSV file references from FROM and JOIN clauses."""
    # Match FROM filename.csv [alias] and JOIN filename.csv [alias]
    pattern = r"(?:FROM|JOIN)\s+(\S+\.csv)(?:\s+(?:AS\s+)?(\w+))?"
    return re.findall(pattern, query, re.IGNORECASE)


def replace_table_refs(query, mapping):
    """Replace CSV filenames with sanitized table names in query."""
    for filepath, alias in mapping:
        table_name = alias or os.path.splitext(os.path.basename(filepath))[0]
        table_name = re.sub(r"[^a-zA-Z0-9_]", "_", table_name)
        query = query.replace(filepath, f'"{table_name}"')
    return query


def format_output(rows, headers, fmt):
    """Format query results."""
    if fmt == "json":
        result = [dict(zip(headers, row)) for row in rows]
        return json.dumps(result, indent=2, default=str)

    elif fmt == "markdown":
        lines = []
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
        for row in rows:
            lines.append("| " + " | ".join(str(v) if v is not None else "" for v in row) + " |")
        return "\n".join(lines)

    elif fmt == "table":
        widths = [len(h) for h in headers]
        str_rows = []
        for row in rows:
            str_row = [str(v) if v is not None else "" for v in row]
            str_rows.append(str_row)
            for i, v in enumerate(str_row):
                widths[i] = max(widths[i], len(v))

        lines = []
        header_line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
        lines.append(header_line)
        lines.append("  ".join("-" * w for w in widths))
        for row in str_rows:
            lines.append("  ".join(v.ljust(widths[i]) for i, v in enumerate(row)))
        return "\n".join(lines)

    else:  # csv
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(rows)
        return output.getvalue().rstrip("\n")


def main():
    parser = argparse.ArgumentParser(
        description="Query CSV files with SQL-like syntax",
        usage="csvql QUERY [--format FORMAT]",
    )
    parser.add_argument("query", help="SQL query (use CSV filenames as table names)")
    parser.add_argument(
        "--format", "-f",
        choices=["csv", "json", "table", "markdown"],
        default="csv",
        help="Output format (default: csv)",
    )
    parser.add_argument("--no-header", action="store_true", help="Omit header row in CSV output")
    args = parser.parse_args()

    query = args.query.strip()

    # Extract CSV file references
    table_refs = extract_tables_from_query(query)
    if not table_refs:
        print("Error: no CSV files found in query. Use 'FROM file.csv' syntax.", file=sys.stderr)
        sys.exit(1)

    # Load CSVs into SQLite
    conn = sqlite3.connect(":memory:")
    for filepath, alias in table_refs:
        table_name, headers = load_csv_to_sqlite(conn, filepath, alias)

    # Replace file references with table names
    sql_query = replace_table_refs(query, table_refs)

    # Execute query
    try:
        cursor = conn.execute(sql_query)
        headers = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
    except sqlite3.Error as e:
        print(f"SQL Error: {e}", file=sys.stderr)
        conn.close()
        sys.exit(1)

    # Format and print
    output = format_output(rows, headers, args.format)
    print(output)

    conn.close()


if __name__ == "__main__":
    main()
