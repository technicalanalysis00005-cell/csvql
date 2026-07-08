#!/usr/bin/env python3
"""Tests for csvql."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest


class TestCsvql(unittest.TestCase):

    def setUp(self):
        """Create temp CSV files for testing."""
        self.tmpdir = tempfile.mkdtemp()

        # Users CSV
        self.users_csv = os.path.join(self.tmpdir, "users.csv")
        with open(self.users_csv, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "name", "age", "city"])
            writer.writerow(["1", "Alice", "30", "Jakarta"])
            writer.writerow(["2", "Bob", "25", "Bandung"])
            writer.writerow(["3", "Charlie", "35", "Jakarta"])
            writer.writerow(["4", "Diana", "28", "Surabaya"])

        # Orders CSV
        self.orders_csv = os.path.join(self.tmpdir, "orders.csv")
        with open(self.orders_csv, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["order_id", "customer_id", "amount"])
            writer.writerow(["101", "1", "500.50"])
            writer.writerow(["102", "2", "300.00"])
            writer.writerow(["103", "1", "750.25"])

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _run(self, query, fmt="csv"):
        script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "csvql.py")
        result = subprocess.run(
            [sys.executable, script, query, "--format", fmt],
            capture_output=True, text=True
        )
        return result

    def test_basic_select(self):
        result = self._run(f"SELECT name, age FROM {self.users_csv}")
        self.assertEqual(result.returncode, 0)
        lines = result.stdout.strip().split("\n")
        self.assertEqual(lines[0], "name,age")
        self.assertEqual(len(lines), 5)  # header + 4 rows

    def test_where_clause(self):
        result = self._run(f"SELECT * FROM {self.users_csv} WHERE age > 28")
        self.assertEqual(result.returncode, 0)
        lines = result.stdout.strip().split("\n")
        self.assertEqual(len(lines), 3)  # header + Alice(30) + Charlie(35)

    def test_order_by(self):
        result = self._run(f"SELECT name FROM {self.users_csv} ORDER BY age DESC")
        self.assertEqual(result.returncode, 0)
        lines = result.stdout.strip().split("\n")
        self.assertIn("Charlie", lines[1])

    def test_limit(self):
        result = self._run(f"SELECT * FROM {self.users_csv} LIMIT 2")
        self.assertEqual(result.returncode, 0)
        lines = result.stdout.strip().split("\n")
        self.assertEqual(len(lines), 3)

    def test_json_output(self):
        result = self._run(f"SELECT name, city FROM {self.users_csv} LIMIT 2", fmt="json")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 2)
        self.assertIn("name", data[0])

    def test_table_output(self):
        result = self._run(f"SELECT name, age FROM {self.users_csv}", fmt="table")
        self.assertEqual(result.returncode, 0)
        self.assertIn("name", result.stdout)
        self.assertIn("---", result.stdout)

    def test_markdown_output(self):
        result = self._run(f"SELECT name FROM {self.users_csv} LIMIT 1", fmt="markdown")
        self.assertEqual(result.returncode, 0)
        self.assertIn("| name |", result.stdout)
        self.assertIn("| --- |", result.stdout)

    def test_no_csv_in_query(self):
        result = self._run("SELECT 1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no CSV files", result.stderr)

    def test_join(self):
        query = (
            f"SELECT u.name, o.order_id, o.amount "
            f"FROM {self.users_csv} u "
            f"JOIN {self.orders_csv} o ON u.id = o.customer_id "
            f"WHERE u.name = 'Alice'"
        )
        result = self._run(query)
        self.assertEqual(result.returncode, 0)
        lines = result.stdout.strip().split("\n")
        self.assertEqual(len(lines), 3)  # header + 2 Alice orders

    def test_aggregate(self):
        query = f"SELECT COUNT(*) as cnt FROM {self.users_csv} WHERE city = 'Jakarta'"
        result = self._run(query)
        self.assertEqual(result.returncode, 0)
        lines = result.stdout.strip().split("\n")
        self.assertEqual(lines[1], "2")


if __name__ == "__main__":
    unittest.main()
