import ast
import io
import json
import logging
import unittest
from pathlib import Path
from types import SimpleNamespace
from contextlib import redirect_stdout
from unittest.mock import Mock, MagicMock

tree = ast.parse(
    Path(__file__).with_name("main.py").read_text(encoding="utf-8")
)

def load_function(node, namespace):
    node.decorator_list = []
    exec(
        compile(ast.Module(body=[node], type_ignores=[]),
                "regression", "exec"),
        namespace
    )
    return namespace[node.name]

memory_class = next(
    n for n in tree.body
    if isinstance(n, ast.ClassDef) and n.name == "MemoryHook"
)

memory_method = next(
    n for n in memory_class.body
    if isinstance(n, ast.FunctionDef)
    and n.name == "save_support_interaction"
)

save_interaction = load_function(memory_method, {
    "AfterInvocationEvent": object,
    "logger": logging.getLogger("test")
})

loyalty_function = next(
    n for n in tree.body
    if isinstance(n, ast.FunctionDef)
    and n.name == "calculate_loyalty_discount"
)

class RegressionTests(unittest.TestCase):

    def test_memory_excludes_tool_results(self):
        hook = SimpleNamespace(
            customer_query="",
            memory_id="test-memory",
            actor_id="CUST-123",
            session_id="test-session",
            memory_client=Mock()
        )

        messages = [
            {"role": "user", "content": [
                {"text": "Track order ORD-001"}
            ]},
            {"role": "user", "content": [
                {"text": "Tool-generated information"},
                {"toolResult": {"status": "success"}}
            ]},
            {"role": "assistant", "content": [
                {"text": "Your order has shipped."}
            ]}
        ]

        event = SimpleNamespace(
            agent=SimpleNamespace(messages=messages)
        )

        save_interaction(hook, event)

        hook.memory_client.create_event.assert_called_once_with(
            memory_id="test-memory",
            actor_id="CUST-123",
            session_id="test-session",
            messages=[
                ("Track order ORD-001", "USER"),
                ("Your order has shipped.", "ASSISTANT")
            ]
        )

        print("Verified event payload:",
              hook.memory_client.create_event.call_args.kwargs)

    def test_memory_preserves_cached_query(self):
        hook = SimpleNamespace(
            customer_query="Original customer query",
            memory_id="test-memory",
            actor_id="CUST-123",
            session_id="test-session",
            memory_client=Mock()
        )

        event = SimpleNamespace(agent=SimpleNamespace(messages=[
            {"role": "user", "content": [
                {"text": "Customer Context: Original customer query"}
            ]},
            {"role": "assistant", "content": [
                {"text": "Customer response"}
            ]}
        ]))

        save_interaction(hook, event)

        self.assertEqual(
            hook.memory_client.create_event.call_args.kwargs["messages"],
            [
                ("Original customer query", "USER"),
                ("Customer response", "ASSISTANT")
            ]
        )

    def test_memory_rejects_invalid_query(self):
        hook = SimpleNamespace(
            customer_query="",
            memory_id="test-memory",
            actor_id="CUST-123",
            session_id="test-session",
            memory_client=Mock()
        )

        event = SimpleNamespace(agent=SimpleNamespace(messages=[
            {"role": "user", "content": [{"text": "   "}]},
            {"role": "user", "content": [
                {"text": "Tool output"},
                {"toolResult": {"status": "success"}}
            ]},
            {"role": "assistant", "content": [
                {"text": "Response"}
            ]}
        ]))

        save_interaction(hook, event)
        hook.memory_client.create_event.assert_not_called()

    def test_loyalty_response_contract(self):
        session = MagicMock()

        calculate = load_function(loyalty_function, {
            "json": json,
            "REGION": "us-east-1",
            "code_session": session,
            "logger": logging.getLogger("test")
        })

        def simulate_interpreter(operation, arguments):
            self.assertEqual(operation, "executeCode")
            self.assertTrue(arguments["clearContext"])
            self.assertEqual(arguments["language"], "python")

            buffer = io.StringIO()

            with redirect_stdout(buffer):
                exec(arguments["code"], {})

            return {"stream": [{"result": {
                "isError": False,
                "structuredContent": {
                    "stdout": buffer.getvalue(),
                    "exitCode": 0
                }
            }}]}

        session.return_value.__enter__.return_value.invoke.side_effect = (
            simulate_interpreter
        )

        success = json.loads(calculate(4250, "Gold", 150.0))

        session.side_effect = RuntimeError("Simulated outage")

        fallback = json.loads(calculate(4250, "Gold", 150.0))

        self.assertEqual(set(success), set(fallback))

        expected = {
            "points_redeemed": (4000, 0),
            "tier_discount_pct": (10.0, 10.0),
            "final_total": (99.0, 135.0),
            "remaining_points": (250, 4250)
        }

        for key, values in expected.items():
            self.assertEqual(success[key], values[0])
            self.assertEqual(fallback[key], values[1])
            self.assertIs(type(success[key]), type(fallback[key]))
            self.assertIn(type(success[key]), (int, float))

        self.assertEqual(success["calculation_mode"], "code-interpreter")
        self.assertEqual(fallback["calculation_mode"], "tier-only fallback")

        print("\nSUCCESS:", json.dumps(success, indent=2))
        print("\nFALLBACK:", json.dumps(fallback, indent=2))
        print("\nIdentical key sets and required numeric types verified.")

if __name__ == "__main__":
    unittest.main(verbosity=2)
