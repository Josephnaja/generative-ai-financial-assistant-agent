# 💰 AI Spending Analyst — Amazon Bedrock Converse API with Tool Use

An AI-powered spending analysis agent built with Amazon Bedrock that reads your transaction data from CSV files, categorizes expenses, calculates budgets, and generates visual charts — all through natural language conversation.

Built as a learning project to explore the fundamentals of building AI agents with Amazon Bedrock's Converse API and tool use pattern.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLI Interface                            │
│                     (main.py — stdin/stdout)                    │
└──────────────┬──────────────────────────────────┬───────────────┘
               │ user query                       │ tool results
               ▼                                  ▲
┌──────────────────────────────────┐   ┌──────────────────────────┐
│    BedrockConverseClient         │   │    Local Tool Handler    │
│    (agent_client.py)             │   │    (main.py)             │
│                                  │   │                          │
│  • Manages conversation history  │   │  Executes tools locally: │
│  • Sends messages via Converse   │◄──│  • get_spending_total    │
│    API with tool definitions     │   │  • get_spending_by_cat.  │
│  • Handles tool_use stop reason  │   │  • get_spending_by_month │
│  • Maps errors to custom types   │   │  • generate_pie_chart    │
│                                  │   │  • generate_bar_chart    │
└──────────┬───────────────────────┘   │  • search_transactions   │
           │                           └──────────┬───────────────┘
           │ Converse API                         │
           ▼                                      │
┌──────────────────────────┐        ┌─────────────┴───────────────┐
│   Amazon Bedrock         │        │     Data Processing Layer   │
│   (Claude 3 model)       │        │                             │
│                          │        │  ┌───────────────────────┐  │
│  • Understands natural   │        │  │  TransactionParser    │  │
│    language queries      │        │  │  (CSV → Transaction)  │  │
│  • Decides which tools   │        │  └───────────────────────┘  │
│    to call               │        │  ┌───────────────────────┐  │
│  • Formats final         │        │  │  ExpenseCategorizer   │  │
│    response to user      │        │  │  (keyword matching)   │  │
│                          │        │  └───────────────────────┘  │
└──────────────────────────┘        │  ┌───────────────────────┐  │
                                    │  │  BudgetCalculator     │  │
                                    │  │  (totals, grouping)   │  │
                                    │  └───────────────────────┘  │
                                    │  ┌───────────────────────┐  │
                                    │  │  ChartGenerator       │  │
                                    │  │  (matplotlib → PNG)   │  │
                                    │  └───────────────────────┘  │
                                    └─────────────────────────────┘
```

### How the Tool Use Loop Works

```
┌──────┐     ┌─────────────┐     ┌─────────────────┐     ┌──────────────┐
│ User │────▶│ Converse API │────▶│ Claude decides   │────▶│ Local Python │
│      │     │ (Bedrock)    │     │ to call a tool   │     │ executes it  │
└──────┘     └──────┬───────┘     └─────────────────┘     └──────┬───────┘
                    │                                            │
                    │◄───────────── tool result ─────────────────┘
                    │
                    ▼
              ┌─────────────┐
              │ Claude forms │
              │ final answer │──────▶ Displayed to user
              └─────────────┘
```

1. You type a natural language question (e.g., "How much did I spend on food?")
2. The Converse API sends your message to Claude along with tool definitions
3. Claude decides which tool(s) to call and returns a `tool_use` response
4. Your local Python code executes the tool (e.g., `BudgetCalculator.by_category()`)
5. The tool result is sent back to Claude
6. Claude interprets the data and responds in natural language

This loop can repeat multiple times if Claude needs to call several tools to answer a complex question.

---

## Demo

### Example Conversation

![Example prompt showing the agent analyzing spending data](Example%20prompt1.png)

### Generated Chart

![Pie chart showing spending breakdown by category](charts/category_breakdown.png)

---

## Features

- **Natural language Q&A** — Ask questions about your spending in plain English
- **CSV transaction parsing** — Load transactions from any CSV with `date,description,amount,category` columns
- **Automatic expense categorization** — Keyword-based categorization into 7 categories (Food, Transport, Entertainment, Utilities, Shopping, Health, Other)
- **Budget calculations** — Total spending, category breakdowns, monthly trends, date-range filtering
- **Chart generation** — Pie charts (category breakdown) and bar charts (monthly trends) saved as PNG files
- **Multi-turn conversation** — The agent remembers context across your conversation
- **Error handling** — Graceful handling of AWS auth errors, service errors, CSV issues, and chart failures

---

## Project Structure

```
.
├── main.py                  # CLI entry point and tool handler
├── agent_client.py          # Bedrock Converse API client with tool definitions
├── transaction_parser.py    # CSV parsing and Transaction dataclass
├── expense_categorizer.py   # Keyword-based expense categorization
├── budget_calculator.py     # Spending totals, grouping, and filtering
├── chart_generator.py       # Pie and bar chart generation (matplotlib)
├── errors.py                # Custom exception hierarchy
├── transactions.csv         # Sample transaction data (you provide this)
└── charts/                  # Generated chart PNGs (created automatically)
```

---

## Prerequisites

- **Python 3.10+**
- **AWS account** with Amazon Bedrock access
- **Model access enabled** for Anthropic Claude 3 Haiku (or your preferred model) in the [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/)
- **AWS credentials** configured via `aws configure`, environment variables, or IAM role

---

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/bedrock-spending-analyst.git
cd bedrock-spending-analyst

# Install dependencies
pip install boto3 matplotlib
```

---

## Configuration

| Environment Variable | Required | Default | Description |
|---|---|---|---|
| `MODEL_ID` | No | `anthropic.claude-3-haiku-20240307-v1:0` | Bedrock model ID |
| `CHART_OUTPUT_DIR` | No | `./charts` | Directory for generated chart PNGs |
| `AWS_REGION` | No | boto3 default | AWS region for Bedrock |
| `AWS_ACCESS_KEY_ID` | Yes* | — | AWS credentials (*if not using IAM role) |
| `AWS_SECRET_ACCESS_KEY` | Yes* | — | AWS credentials (*if not using IAM role) |

---

## Usage

### 1. Prepare your CSV

Create a CSV file with your transaction data. The `category` column is optional — the agent will auto-categorize based on the description if left empty.

```csv
date,description,amount,category
2024-01-15,Grocery Store,45.50,
2024-01-16,Uber Ride,12.00,
2024-01-17,Netflix Subscription,15.99,
2024-01-20,Electric Bill,89.00,
2024-02-01,Amazon Purchase,67.30,
2024-02-05,Gym Membership,40.00,
2024-02-10,Coffee Shop,5.75,
2024-02-15,Restaurant Dinner,52.00,
2024-03-01,Gas Station,38.50,
2024-03-10,Spotify,9.99,
```

### 2. Run the agent

```bash
python main.py transactions.csv
```

### 3. Start asking questions

```
Loaded 10 transactions from transactions.csv
Ask me anything about your spending! (type 'exit' to quit)

You: How much did I spend in total?
Agent: Based on your transaction data, your total spending is $360.03 across 10 transactions.

You: Show me a breakdown by category
Agent: Here's your spending breakdown by category:
  • Food: $103.25 (28.7%)
  • Entertainment: $25.98 (7.2%)
  • Transport: $50.50 (14.0%)
  • Utilities: $89.00 (24.7%)
  • Shopping: $67.30 (18.7%)
  • Health: $40.00 (11.1%)

You: Generate a pie chart of my spending
Agent: I've generated a pie chart of your spending by category.
The chart has been saved to ./charts/category_breakdown.png

You: What did I spend on food in February?
Agent: In February 2024, you spent $57.75 on food, from two transactions:
  • Coffee Shop — $5.75
  • Restaurant Dinner — $52.00

You: Show me monthly trends as a bar chart
Agent: I've generated a bar chart showing your monthly spending trends.
The chart has been saved to ./charts/monthly_trends.png

You: exit
Goodbye!
```

---

## Available Tools

The agent has access to 6 tools that it calls automatically based on your questions:

| Tool | Description |
|---|---|
| `get_spending_total` | Calculate total spending, optionally filtered by date range |
| `get_spending_by_category` | Get spending totals grouped by expense category |
| `get_spending_by_month` | Get spending totals grouped by calendar month |
| `generate_pie_chart` | Generate a category breakdown pie chart (saved as PNG) |
| `generate_bar_chart` | Generate a monthly trends bar chart (saved as PNG) |
| `search_transactions` | Search transactions by description keyword |

All tools support optional `start_date` and `end_date` parameters for date-range filtering.

---

## Expense Categories

Transactions are automatically categorized using keyword matching:

| Category | Example Keywords |
|---|---|
| Food | grocery, restaurant, cafe, coffee, pizza, lunch, dinner |
| Transport | uber, lyft, gas, fuel, parking, bus, train, taxi, flight |
| Entertainment | movie, netflix, spotify, game, concert, subscription |
| Utilities | electric, water, internet, phone, utility, cable |
| Shopping | amazon, store, mall, clothing, shoes, electronics |
| Health | pharmacy, doctor, hospital, gym, fitness, medical |
| Other | Anything that doesn't match the above |

If your CSV already has categories, valid ones are retained (case-insensitive).

---

## How It Works

This project uses the **Amazon Bedrock Converse API** with the **tool use** pattern (also known as function calling). Here's the key concept:

1. **Tool definitions** are sent to the model alongside each conversation message. These describe what functions are available and their parameters.

2. **The model decides** when to call a tool based on the user's question. For example, if you ask "How much did I spend on food?", Claude will call `get_spending_by_category`.

3. **Local execution** — when the model requests a tool call, your Python code executes it locally (no Lambda functions or cloud infrastructure needed beyond Bedrock itself).

4. **Result interpretation** — the tool result (JSON data) is sent back to the model, which then formats a natural language response for the user.

This pattern keeps things simple: the model handles natural language understanding and response generation, while your local code handles all the data processing.

---

## Enabling Model Access in Amazon Bedrock

Before running the agent, you need to enable access to the Claude model:

1. Go to the [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/)
2. Click **Model access** in the left sidebar
3. Click **Manage model access**
4. Check the box next to **Anthropic Claude 3 Haiku** (or your preferred model)
5. Click **Save changes**
6. Wait for the status to show **Access granted**

---

## CLI Commands

| Command | Action |
|---|---|
| `exit` or `quit` | End the session |
| `new` or `reset` | Clear conversation history and start fresh |
| `Ctrl+C` | Force quit |

---

## Error Handling

The agent handles errors gracefully and continues the conversation:

- **AWS auth errors** — Prompts you to check credentials/permissions
- **Model not found** — Suggests checking the model ID and region
- **Service errors** — Displays the error and lets you retry
- **CSV errors** — Reports file issues at startup
- **Chart errors** — Reports save failures without crashing

---

## License

MIT

---

## Built With

- [Amazon Bedrock](https://aws.amazon.com/bedrock/) — Foundation model hosting and Converse API
- [Anthropic Claude](https://www.anthropic.com/claude) — Language model for natural language understanding
- [boto3](https://boto3.amazonaws.com/v1/documentation/api/latest/) — AWS SDK for Python
- [matplotlib](https://matplotlib.org/) — Chart generation
- [Python 3.10+](https://www.python.org/) — Runtime
