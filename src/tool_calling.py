import json

from src.llm_client import ask_llm

MAX_ITERATIONS = 5


def ask_with_tools(
    prompt: str, model: str, api_key: str, tools: dict, system_prompt: str | None = None
) -> str:
    history = []
    if system_prompt:
        history.append({"role": "system", "content": system_prompt})
    history.append({"role": "user", "content": prompt})
    for _ in range(MAX_ITERATIONS):
        message = ask_llm(history, model, api_key, tools["descriptions"])
        answer = message.get("content")
        if tool_calls := message.get("tool_calls"):
            history.append(
                {"role": "assistant", "content": answer, "tool_calls": tool_calls}
            )
            for call in tool_calls:
                action = call["function"]
                action_name = action.get("name")
                if not action_name or action_name not in tools["functions"]:
                    history.append(
                        {
                            "role": "tool",
                            "tool_call_id": call["id"],
                            "content": f"{action_name} is incorrect name of the function, choose one of: {', '.join(tools['functions'])}",
                        }
                    )
                    continue
                try:
                    history.append(
                        {
                            "role": "tool",
                            "tool_call_id": call["id"],
                            "content": json.dumps(
                                tools["functions"][action_name](
                                    **json.loads(action["arguments"])
                                )
                            ),
                        }
                    )
                except (TypeError, json.JSONDecodeError) as e:
                    history.append(
                        {
                            "role": "tool",
                            "tool_call_id": call["id"],
                            "content": f"{e}",
                        }
                    )
        else:
            if not answer:
                raise RuntimeError(f"Model {model} returned an empty answer")
            return answer
    raise RuntimeError(
        f"Model {model} did not finish within {MAX_ITERATIONS} iterations (tool calls limit reached)"
    )
