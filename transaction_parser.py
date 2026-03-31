"""Parse CSV transaction files into Transaction records and format them back."""

import csv
import datetime
import io
import logging
from dataclasses import dataclass

from errors import CSVParseError

logger = logging.getLogger(__name__)


@dataclass
class Transaction:
    """A single financial transaction."""

    date: datetime.date
    description: str
    amount: float
    category: str


class TransactionParser:
    """Parses CSV files into Transaction records and formats them back."""

    @staticmethod
    def parse(file_path: str) -> list[Transaction]:
        """
        Read a CSV file and return a list of Transaction records.
        Skips rows with invalid dates or non-numeric amounts, logging warnings.

        Args:
            file_path: Path to the CSV file.

        Returns:
            List of valid Transaction records.

        Raises:
            CSVParseError: If the file cannot be read.
        """
        try:
            with open(file_path, newline="", encoding="utf-8") as f:
                return TransactionParser._parse_rows(csv.DictReader(f))
        except (FileNotFoundError, PermissionError, OSError) as exc:
            raise CSVParseError(f"Could not read CSV file: {exc}") from exc

    @staticmethod
    def parse_text(csv_text: str) -> list[Transaction]:
        """
        Parse CSV text content (not a file) into Transaction records.

        Args:
            csv_text: CSV content as a string.

        Returns:
            List of valid Transaction records.
        """
        reader = csv.DictReader(io.StringIO(csv_text))
        return TransactionParser._parse_rows(reader)

    @staticmethod
    def format(transactions: list[Transaction]) -> str:
        """
        Format Transaction records back into CSV text with header row.

        Args:
            transactions: List of Transaction records.

        Returns:
            CSV-formatted string.
        """
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["date", "description", "amount", "category"])
        for t in transactions:
            writer.writerow([t.date.isoformat(), t.description, t.amount, t.category])
        return output.getvalue()

    @staticmethod
    def _parse_rows(reader: csv.DictReader) -> list[Transaction]:
        """Parse rows from a DictReader, skipping invalid rows with warnings."""
        transactions: list[Transaction] = []
        for row in reader:
            # Parse date
            raw_date = row.get("date", "").strip()
            try:
                date = datetime.date.fromisoformat(raw_date)
            except (ValueError, TypeError):
                logger.warning("Skipping row with invalid date: %s", raw_date)
                continue

            # Parse amount
            raw_amount = row.get("amount", "").strip()
            try:
                amount = float(raw_amount)
            except (ValueError, TypeError):
                logger.warning("Skipping row with non-numeric amount: %s", raw_amount)
                continue

            description = row.get("description", "").strip()
            category = row.get("category", "").strip()

            transactions.append(Transaction(date=date, description=description, amount=amount, category=category))

        return transactions
