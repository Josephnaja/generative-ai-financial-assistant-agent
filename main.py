"""CLI entry point for the spending analysis agent."""

import datetime
import json
import os
import sys

from agent_client import BedrockConverseClient
from budget_calculator import BudgetCalculator
from chart_generator import ChartGenerator
from errors import SpendingAgentError
from expense_categorizer import ExpenseCategorizer
from transaction_parser import Transaction, TransactionParser


# Global state set at startup
_transactions: list[Transaction] = []
_chart_generator: ChartGenerator | None = None


def _parse_date(date_str: str | None) -> datetime.date | None:
    """Parse an optional date string, returning None if empty or invalid."""
    if not date_str:
        return None
    try:
        return datetime.date.fromisoformat(date_str)
    except ValueError:
        return None


def _filter(txns: list[Transaction], inputs: dict) -> list[Transaction]:
    """Apply optional date filtering from tool inputs."""
    start = _parse_date(inputs.get("start_date"))
    end = _parse_date(inputs.get("end_date"))
    if start and end:
        return BudgetCalculator.filter_by_date(txns, start, end)
    if start:
        return [t for t in txns if t.date >= start]
    if end:
        return [t for t in txns if t.date <= end]
    return txns


def handle_tool(tool_name: str, tool_input: dict) -> str:
    """Execute a tool locally and return the result as a string."""
    filtered = _filter(_transactions, tool_input)

    if tool_name == "get_spending_total":
        total = BudgetCalculator.total(filtered)
        return json.dumps({"total": round(total, 2), "transaction_count": len(filtered)})

    if tool_name == "get_spending_by_category":
        by_cat = BudgetCalculator.by_category(filtered)
        rounded = {k: round(v, 2) for k, v in by_cat.items()}
        return json.dumps({"by_category": rounded, "total": round(sum(by_cat.values()), 2)})

    if tool_name == "get_spending_by_month":
        by_month = BudgetCalculator.by_month(filtered)
        rounded = {k: round(v, 2) for k, v in sorted(by_month.items())}
        return json.dumps({"by_month": rounded, "total": round(sum(by_month.values()), 2)})

    if tool_name == "generate_pie_chart":
        by_cat = BudgetCalculator.by_category(filtered)
        path = _chart_generator.pie_chart(by_cat)
        if path:
            return json.dumps({"chart_path": path, "message": f"Pie chart saved to {path}"})
        return json.dumps({"message": "No data to chart."})

    if tool_name == "generate_bar_chart":
        by_month = BudgetCalculator.by_month(filtered)
        path = _chart_generator.bar_chart(by_month)
        if path:
            return json.dumps({"chart_path": path, "message": f"Bar chart saved to {path}"})
        return json.dumps({"message": "No data to chart."})

    if tool_name == "search_transactions":
        keyword = tool_input.get("keyword", "").lower()
        matches = [t for t in filtered if keyword in t.description.lower()]
        results = [
            {"date": t.date.isoformat(), "description": t.description,
             "amount": round(t.amount, 2), "category": t.category}
            for t in matches
        ]
        return json.dumps({"matches": results, "count": len(results)})

    return json.dumps({"error": f"Unknown tool: {tool_name}"})


def main() -> None:
    """Run the spending agent CLI loop."""
    global _transactions, _chart_generator

    model_id = os.environ.get("MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0")
    chart_output_dir = os.environ.get("CHART_OUTPUT_DIR", "./charts")

    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <csv_file_path>")
        sys.exit(1)

    csv_path = sys.argv[1]

    # Parse and categorize transactions at startup
    try:
        _transactions = TransactionParser.parse(csv_path)
        _transactions = ExpenseCategorizer.categorize(_transactions)
    except SpendingAgentError as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    print(f"Loaded {len(_transactions)} transactions from {csv_path}")
    print("Ask me anything about your spending! (type 'exit' to quit)\n")

    client = BedrockConverseClient(model_id=model_id)
    _chart_generator = ChartGenerator(chart_output_dir)

    try:
        while True:
            try:
                user_input = input("You: ").strip()
            except EOFError:
                break

            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit"):
                print("Goodbye!")
                break
            if user_input.lower() in ("new", "reset"):
                client.reset()
                print("Conversation reset.\n")
                continue

            try:
                response = client.converse(user_input, handle_tool)
                print(f"Agent: {response}\n")
            except SpendingAgentError as exc:
                print(f"Error: {exc}\n")
    except KeyboardInterrupt:
        print("\nGoodbye!")


if __name__ == "__main__":
    main()
