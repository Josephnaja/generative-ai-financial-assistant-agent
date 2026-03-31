"""Chart generation for spending analysis using matplotlib."""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from errors import ChartError


class ChartGenerator:
    """Generates pie and bar charts from spending data."""

    def __init__(self, output_dir: str = "./charts"):
        """
        Args:
            output_dir: Directory where PNG files are saved.
        """
        self.output_dir = output_dir

    def pie_chart(
        self,
        category_data: dict[str, float],
        filename: str = "category_breakdown.png",
    ) -> str | None:
        """
        Generate a pie chart of spending by category and save as PNG.

        Args:
            category_data: Dict mapping category names to spending amounts.
            filename: Output filename.

        Returns:
            Full path to the saved PNG file, or None if data is empty.

        Raises:
            ChartError: If the chart cannot be saved.
        """
        if not category_data:
            return None

        try:
            os.makedirs(self.output_dir, exist_ok=True)

            fig, ax = plt.subplots()
            ax.pie(
                category_data.values(),
                labels=category_data.keys(),
                autopct="%1.1f%%",
            )
            ax.set_title("Spending by Category")

            path = os.path.join(self.output_dir, filename)
            fig.savefig(path)
            plt.close(fig)
            return path
        except OSError as exc:
            raise ChartError(f"Could not save chart: {exc}") from exc

    def bar_chart(
        self,
        monthly_data: dict[str, float],
        filename: str = "monthly_trends.png",
    ) -> str | None:
        """
        Generate a bar chart of monthly spending and save as PNG.

        Args:
            monthly_data: Dict mapping month strings (YYYY-MM) to spending amounts.
            filename: Output filename.

        Returns:
            Full path to the saved PNG file, or None if data is empty.

        Raises:
            ChartError: If the chart cannot be saved.
        """
        if not monthly_data:
            return None

        try:
            os.makedirs(self.output_dir, exist_ok=True)

            fig, ax = plt.subplots()
            ax.bar(list(monthly_data.keys()), list(monthly_data.values()))
            ax.set_title("Monthly Spending")
            ax.set_xlabel("Month")
            ax.set_ylabel("Amount")
            plt.xticks(rotation=45, ha="right")
            plt.tight_layout()

            path = os.path.join(self.output_dir, filename)
            fig.savefig(path)
            plt.close(fig)
            return path
        except OSError as exc:
            raise ChartError(f"Could not save chart: {exc}") from exc
