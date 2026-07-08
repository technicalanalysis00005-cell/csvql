# csvql

Query CSV files with SQL-like syntax from the command line.

## Install

```bash
pip install csvql
```

Or run directly:

```bash
python csvql.py "SELECT * FROM data.csv WHERE age > 30"
```

## Usage

```bash
# Basic select
csvql "SELECT name, age FROM users.csv"

# Where clause
csvql "SELECT * FROM sales.csv WHERE amount > 1000"

# Order by
csvql "SELECT * FROM employees.csv ORDER BY salary DESC"

# Limit
csvql "SELECT * FROM logs.csv LIMIT 10"

# Aggregate functions
csvql "SELECT COUNT(*), AVG(price) FROM products.csv GROUP BY category"

# Join two CSV files
csvql "SELECT a.name, b.order_id FROM customers.csv a JOIN orders.csv b ON a.id = b.customer_id"

# Multiple conditions
csvql "SELECT * FROM data.csv WHERE age > 25 AND city = 'Jakarta'"

# Output formats
csvql "SELECT * FROM data.csv" --format json
csvql "SELECT * FROM data.csv" --format table
csvql "SELECT * FROM data.csv" --format markdown
```

## Features

- SQL SELECT queries on CSV files
- WHERE, ORDER BY, GROUP BY, LIMIT, HAVING
- Aggregate functions: COUNT, SUM, AVG, MIN, MAX
- JOIN between CSV files
- Output as CSV, JSON, table, or markdown
- Auto-detect column types (int, float, string)
- Handle quoted fields and special characters
- No external dependencies (stdlib only)

## How it works

csvql loads CSV files into an in-memory SQLite database, executes your SQL query, and outputs the results. Column names are inferred from the CSV header row.

## License

MIT
