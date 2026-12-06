import json
import unittest

from hermes_bcc.research import register_research_tool, research_query


class Context:
    def __init__(self):
        self.calls = []
        self.tool = None

    def get_config(self, key, default=None):
        return default

    def call_mcp(self, server, tool, arguments=None, **kwargs):
        self.calls.append({"server": server, "tool": tool, "arguments": arguments})
        return {"ok": True, "result": {"records": []}}

    def register_tool(self, name, toolset, schema, handler, **kwargs):
        self.tool = {"name": name, "handler": handler, "schema": schema}


def public_request():
    return {
        "source": "fedlex-sparql",
        "tool": "get_article",
        "arguments": {"query": "characteristic performance"},
        "privacy_review": {
            "status": "public",
            "confirmed_no_client_data": True,
        },
        "run_id": "2026-12-06-research-test",
    }


class ResearchTests(unittest.TestCase):
    def test_public_legal_concept_uses_mocked_native_mcp(self):
        context = Context()
        result = json.loads(research_query(context, public_request()))

        self.assertTrue(result["success"])
        self.assertEqual(context.calls[0]["server"], "fedlex-sparql")
        self.assertEqual(context.calls[0]["arguments"], {"query": "characteristic performance"})

    def test_missing_or_incomplete_privacy_review_blocks_before_mcp(self):
        context = Context()
        request = public_request()
        del request["privacy_review"]
        result = json.loads(research_query(context, request))
        self.assertEqual(result["contract"], "AgentError")
        self.assertEqual(result["code"], "privacy_blocked")
        self.assertEqual(context.calls, [])

        request = public_request()
        request["privacy_review"] = {
            "status": "anonymized",
            "confirmed_no_client_data": True,
            "identifiers_removed": False,
        }
        result = json.loads(research_query(context, request))
        self.assertEqual(result["code"], "privacy_blocked")
        self.assertEqual(context.calls, [])

    def test_client_fields_and_privilege_markers_block_before_mcp(self):
        for arguments in (
            {"client_name": "Synthetic Client", "query": "contract"},
            {"facts": ["Synthetic fact"], "query": "contract"},
            {"query": "segreto professionale"},
        ):
            with self.subTest(arguments=arguments):
                context = Context()
                request = public_request()
                request["arguments"] = arguments
                result = json.loads(research_query(context, request))
                self.assertEqual(result["code"], "privacy_blocked")
                self.assertEqual(context.calls, [])

    def test_unknown_source_fails_without_mcp(self):
        context = Context()
        request = public_request()
        request["source"] = "unknown"
        result = json.loads(research_query(context, request))
        self.assertEqual(result["code"], "source_unavailable")
        self.assertEqual(context.calls, [])

    def test_direct_native_legal_mcp_is_blocked_by_hook(self):
        from hermes_bcc.privacy import register_privacy_hook

        class HookContext(Context):
            def register_hook(self, name, callback):
                self.callback = callback

        context = HookContext()
        register_privacy_hook(context)
        result = context.callback(
            "mcp__fedlex-sparql__get_article",
            {"query": "characteristic performance"},
        )
        self.assertEqual(result["action"], "block")
        self.assertIn("bcc_research_query", result["message"])

    def test_failed_hermes_envelope_is_source_unavailable(self):
        class FailedContext(Context):
            def call_mcp(self, server, tool, arguments=None, **kwargs):
                self.calls.append((server, tool, arguments))
                return {"ok": False, "error": "missing required parameter"}

        context = FailedContext()
        result = json.loads(research_query(context, public_request()))
        self.assertEqual(result["contract"], "AgentError")
        self.assertEqual(result["code"], "source_unavailable")
        self.assertIn("arguments", result["suggested_next_step"])
        self.assertNotIn("mcp_allowlist", result["suggested_next_step"])
        self.assertIn("missing required parameter", result["message"])

    def test_auth_and_denied_approval_do_not_suggest_argument_changes(self):
        for detail, expected in (
            ("MCP server requires re-authentication", "authentication"),
            ("The user denied tool approval", "approval"),
        ):
            with self.subTest(detail=detail):
                class FailedContext(Context):
                    def call_mcp(self, server, tool, arguments=None, **kwargs):
                        return {"ok": False, "error": detail}

                result = json.loads(research_query(FailedContext(), public_request()))
                guidance = result["suggested_next_step"].lower()
                self.assertIn(expected, guidance)
                self.assertNotIn("correct the tool arguments", guidance)

    def test_missing_grant_or_connection_has_setup_guidance(self):
        class DeniedContext(Context):
            def call_mcp(self, server, tool, arguments=None, **kwargs):
                raise PermissionError("source is not allowed")

        result = json.loads(research_query(DeniedContext(), public_request()))
        self.assertEqual(result["code"], "source_unavailable")
        self.assertIn("mcp_servers", result["suggested_next_step"])
        self.assertIn("mcp_allowlist", result["suggested_next_step"])

    def test_categorized_install_uses_effective_plugin_grant_key(self):
        class CategorizedContext(Context):
            plugin_id = "legal/hermes-native"

            def call_mcp(self, server, tool, arguments=None, **kwargs):
                raise PermissionError("source is not allowed")

        result = json.loads(research_query(CategorizedContext(), public_request()))
        self.assertIn(
            "plugins.entries.legal/hermes-native.mcp_allowlist",
            result["suggested_next_step"],
        )

    def test_tool_registration_exposes_required_privacy_inputs(self):
        context = Context()
        register_research_tool(context)
        self.assertEqual(context.tool["name"], "bcc_research_query")
        self.assertEqual(
            context.tool["schema"]["parameters"]["required"],
            ["source", "tool", "arguments", "privacy_review", "run_id"],
        )
        result = json.loads(context.tool["handler"](public_request()))
        self.assertTrue(result["success"])


if __name__ == "__main__":
    unittest.main()
