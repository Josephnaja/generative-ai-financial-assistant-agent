"""Bedrock Converse API client with local tool use support."""

import json
import datetime

import boto3
from botocore.exceptions import ClientError, EndpointConnectionError

from errors import (
    AgentAuthError,
    AgentNotFoundError,
    AgentServiceError,
    AgentUnexpectedError,
)

# Tool definitions that tell the model what functions are available
TOOL_CONFIG = {
    "tools": [
        {
            "toolSpec": {
                "name": "get_spending_total",
                "description": "Calculate the total spending across all transactions, optionally filtered by date range.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "start_date": {
                                "type": "string",
                                "description": "Optional start date (YYYY-MM-DD) to filter transactions.",
                            },
                            "end_date": {
                                "type": "string",
                                "description": "Optional end date (YYYY-MM-DD) to filter transactions.",
                            },
                        },
                        "required": [],
                    }
                },
            }
        },
        {
            "toolSpec": {
                "name": "get_spending_by_category",
                "description": "Get spending totals broken down by expense category.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "start_date": {
                                "type": "string",
                                "description": "Optional start date (YYYY-MM-DD) to filter.",
                            },
                            "end_date": {
                                "type": "string",
                                "description": "Optional end date (YYYY-MM-DD) to filter.",
                            },
                        },
                        "required": [],
                    }
                },
            }
        },
        {
            "toolSpec": {
                "name": "get_spending_by_month",
                "description": "Get spending totals broken down by month.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "start_date": {
                                "type": "string",
                                "description": "Optional start date (YYYY-MM-DD) to filter.",
                            },
                            "end_date": {
                                "type": "string",
                                "description": "Optional end date (YYYY-MM-DD) to filter.",
                            },
                        },
                        "required": [],
                    }
                },
            }
        },
        {
            "toolSpec": {
                "name": "generate_pie_chart",
                "description": "Generate a pie chart showing spending breakdown by category. Returns the file path of the saved PNG.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "start_date": {
                                "type": "string",
                                "description": "Optional start date (YYYY-MM-DD) to filter.",
                            },
                            "end_date": {
                                "type": "string",
                                "description": "Optional end date (YYYY-MM-DD) to filter.",
                            },
                        },
                        "required": [],
                    }
                },
            }
        },
        {
            "toolSpec": {
                "name": "generate_bar_chart",
                "description": "Generate a bar chart showing monthly spending trends. Returns the file path of the saved PNG.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "start_date": {
                                "type": "string",
                                "description": "Optional start date (YYYY-MM-DD) to filter.",
                            },
                            "end_date": {
                                "type": "string",
                                "description": "Optional end date (YYYY-MM-DD) to filter.",
                            },
                        },
                        "required": [],
                    }
                },
            }
        },
        {
            "toolSpec": {
                "name": "search_transactions",
                "description": "Search transactions by description keyword. Returns matching transactions.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "keyword": {
                                "type": "string",
                                "description": "Keyword to search for in transaction descriptions.",
                            },
                        },
                        "required": ["keyword"],
                    }
                },
            }
        },
    ]
}


class BedrockConverseClient:
    """Bedrock Converse API client with tool use for spending analysis."""

    def __init__(self, model_id: str = "anthropic.claude-3-haiku-20240307-v1:0", region: str | None = None):
        self._model_id = model_id
        self._messages: list[dict] = []
        self._system_prompt = (
            "You are a spending analysis assistant. You help users understand their "
            "financial transactions. Use the available tools to look up spending data, "
            "generate charts, and answer questions. Always use tools to get real data "
            "rather than guessing. When presenting numbers, format them as currency."
        )
        kwargs: dict[str, str] = {}
        if region is not None:
            kwargs["region_name"] = region
        self._client = boto3.client("bedrock-runtime", **kwargs)

    def converse(self, user_text: str, tool_handler) -> str:
        """
        Send a message and handle tool use loops until the model produces a final text response.

        Args:
            user_text: The user's natural language query.
            tool_handler: A callable(tool_name, tool_input) -> str that executes tools locally.

        Returns:
            The final text response from the model.
        """
        self._messages.append({
            "role": "user",
            "content": [{"text": user_text}],
        })

        try:
            while True:
                response = self._call_converse()
                stop_reason = response.get("stopReason", "")
                assistant_content = response["output"]["message"]["content"]

                self._messages.append({
                    "role": "assistant",
                    "content": assistant_content,
                })

                if stop_reason == "tool_use":
                    tool_results = self._process_tool_calls(assistant_content, tool_handler)
                    self._messages.append({
                        "role": "user",
                        "content": tool_results,
                    })
                    continue

                # Extract final text response
                return self._extract_text(assistant_content)

        except ClientError as exc:
            # Remove the user message on failure to keep history clean
            self._messages.pop()
            raise self._map_client_error(exc) from exc
        except EndpointConnectionError as exc:
            self._messages.pop()
            raise AgentServiceError(str(exc)) from exc
        except Exception as exc:
            self._messages.pop()
            raise AgentUnexpectedError(str(exc)) from exc

    def reset(self) -> None:
        """Clear conversation history."""
        self._messages.clear()

    def _call_converse(self) -> dict:
        """Make the actual Converse API call."""
        return self._client.converse(
            modelId=self._model_id,
            messages=self._messages,
            system=[{"text": self._system_prompt}],
            toolConfig=TOOL_CONFIG,
        )

    @staticmethod
    def _process_tool_calls(content: list[dict], tool_handler) -> list[dict]:
        """Extract tool use blocks, execute them, and return toolResult blocks."""
        results = []
        for block in content:
            if "toolUse" in block:
                tool_use = block["toolUse"]
                tool_name = tool_use["name"]
                tool_input = tool_use["input"]
                tool_use_id = tool_use["toolUseId"]

                try:
                    result = tool_handler(tool_name, tool_input)
                    results.append({
                        "toolResult": {
                            "toolUseId": tool_use_id,
                            "content": [{"text": result}],
                        }
                    })
                except Exception as e:
                    results.append({
                        "toolResult": {
                            "toolUseId": tool_use_id,
                            "content": [{"text": f"Error: {e}"}],
                            "status": "error",
                        }
                    })
        return results

    @staticmethod
    def _extract_text(content: list[dict]) -> str:
        """Extract text from assistant content blocks."""
        parts = [block["text"] for block in content if "text" in block]
        return "\n".join(parts) if parts else "(No response)"

    @staticmethod
    def _map_client_error(exc: ClientError) -> Exception:
        code = exc.response.get("Error", {}).get("Code", "")
        message = str(exc)
        if code in ("AccessDeniedException", "UnrecognizedClientException"):
            return AgentAuthError(message)
        if code == "ResourceNotFoundException":
            return AgentNotFoundError(message)
        if code in ("ThrottlingException", "ServiceUnavailableException"):
            return AgentServiceError(message)
        return AgentUnexpectedError(message)
