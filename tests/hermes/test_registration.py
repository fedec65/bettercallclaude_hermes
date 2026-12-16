import importlib.util
import re
import sys
import tempfile
import unittest
from pathlib import Path

from hermes_bcc.skills import read_frontmatter


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class RecordingContext:
    def __init__(self):
        self.commands = {}
        self.skills = {}
        self.skill_metadata = {}
        self.tools = {}
        self.hooks = {}
        self.injected_messages = []
        self.accept_injection = True

    def register_hook(self, name, callback):
        self.hooks[name] = callback

    def register_tool(self, name, toolset, schema, handler, **kwargs):
        self.tools[name] = {
            "toolset": toolset,
            "schema": schema,
            "handler": handler,
            "options": kwargs,
        }

    def inject_message(self, content, role="user", **kwargs):
        self.injected_messages.append({"content": content, "role": role, **kwargs})
        return self.accept_injection

    def register_command(self, name, handler, description="", args_hint=""):
        self.commands[name] = {
            "handler": handler,
            "description": description,
            "args_hint": args_hint,
        }

    def register_skill(self, name, path, description="", frontmatter=None):
        self.skills[name] = Path(path)
        self.skill_metadata[name] = {
            "description": description,
            "frontmatter": frontmatter or {},
        }


class RegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "bcc_hermes_plugin",
            PROJECT_ROOT / "__init__.py",
            submodule_search_locations=[str(PROJECT_ROOT)],
        )
        cls.plugin = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.plugin
        original_path = sys.path[:]
        sys.path[:] = [
            path for path in sys.path
            if Path(path or ".").resolve() != PROJECT_ROOT
        ]
        try:
            spec.loader.exec_module(cls.plugin)
        finally:
            sys.path[:] = original_path

    def test_register_loads_shared_skills_and_hyphenated_commands(self):
        context = RecordingContext()

        self.plugin.register(context)

        self.assertEqual(set(context.commands), {
            "intl-legal",
            "intl-jurisdiction",
            "intl-conflict",
            "intl-research",
            "intl-compare",
            "intl-draft",
            "intl-horizon",
            "intl-cite",
            "intl-coverage",
            "intl-doctor",
            "intl-privacy",
            "intl-matter",
            "intl-supervise",
        })
        self.assertTrue({
            "intl-legal",
            "intl-jurisdiction",
            "intl-orchestrator",
            "jurisdiction-resolver",
            "intl-legal-researcher",
            "conflict-of-laws-agent",
            "civil-law-expert",
            "adversary",
            "local-counsel-gatekeeper",
            "intl-citation-specialist",
            "intl-summarizer",
            "intl-compare",
            "intl-draft",
            "intl-horizon",
        }.issubset(set(context.skills)))
        self.assertNotIn("intl:legal", context.commands)
        for name, path in context.skills.items():
            self.assertTrue(path.is_file(), path)

    def test_register_adds_native_privacy_hook(self):
        context = RecordingContext()
        self.plugin.register(context)
        self.assertEqual(set(context.hooks), {"pre_tool_call"})

    def test_register_exposes_skill_activation_metadata(self):
        context = RecordingContext()
        self.plugin.register(context)

        for name, metadata in context.skill_metadata.items():
            self.assertIn("Do NOT use", metadata["description"])
            self.assertEqual(metadata["frontmatter"]["name"], name)
            self.assertEqual(
                metadata["frontmatter"]["description"],
                metadata["description"],
            )

    def test_read_frontmatter_unfolds_yaml_descriptions(self):
        with tempfile.TemporaryDirectory() as directory:
            skill_md = Path(directory) / "SKILL.md"
            skill_md.write_text(
                "---\n"
                "name: intl-legal\n"
                "description: >-\n"
                "  Installation check.\n"
                "  Do NOT use for legal research.\n"
                "---\n",
                encoding="utf-8",
            )
            frontmatter = read_frontmatter(skill_md)

        self.assertEqual(
            frontmatter["description"],
            "Installation check. Do NOT use for legal research.",
        )

    def test_register_adds_contract_delegation_tool(self):
        context = RecordingContext()
        self.plugin.register(context)

        self.assertEqual(set(context.tools), {
            "bcc_delegate_contract",
            "bcc_delivery_guard",
            "bcc_matter_store",
            "bcc_research_query",
            "bcc_source_select",
        })
        self.assertEqual(
            context.tools["bcc_delegate_contract"]["toolset"],
            "bettercallclaude-international",
        )

    def test_commands_inject_selected_operational_skill(self):
        context = RecordingContext()
        self.plugin.register(context)

        for command_name, command in context.commands.items():
            result = command["handler"]("example question")
            self.assertIsNone(result)
            message = context.injected_messages[-1]["content"]
            self.assertIn(f'User invoked "{command_name}"', message)
            self.assertIn("example question", message)

    def test_commands_require_a_question(self):
        context = RecordingContext()
        self.plugin.register(context)

        for command_name, command in context.commands.items():
            message = command["handler"]("  ")
            if command_name in {"intl-doctor", "intl-privacy"}:
                self.assertIsNone(message)
            else:
                self.assertIn(f"Usage: /{command_name}", message)
        self.assertEqual(len(context.injected_messages), 2)

    def test_uc2_fixture_command_includes_bundled_official_records(self):
        context = RecordingContext()
        self.plugin.register(context)

        result = context.commands["intl-legal"]["handler"]("--fixture uc2")

        self.assertIsNone(result)
        message = context.injected_messages[-1]["content"]
        self.assertIn("explicitly requested the bundled UC2 fixture", message)
        self.assertIn("S-ROM-I-4", message)
        self.assertIn("S-LUGANO-ENFORCEMENT", message)
        self.assertIn("PARTY_A", message)

    def test_commands_report_rejected_injection_without_legal_analysis(self):
        context = RecordingContext()
        context.accept_injection = False
        self.plugin.register(context)

        for command_name, command in context.commands.items():
            message = command["handler"]("example question")
            self.assertIn(
                f'skill_view("bettercallclaude-international:{command_name}")',
                message,
            )
            self.assertIn("No legal analysis was performed", message)

    def test_every_skill_view_reference_resolves_to_a_registered_skill(self):
        context = RecordingContext()
        self.plugin.register(context)

        pattern = re.compile(r'skill_view\(\s*"bettercallclaude-international:([a-z0-9-]+)"')
        for skill_file in sorted(PROJECT_ROOT.glob("skills/*/SKILL.md")):
            source = skill_file.read_text(encoding="utf-8")
            for referenced in pattern.findall(source):
                with self.subTest(skill=skill_file.parent.name, reference=referenced):
                    self.assertIn(referenced, context.skills)


if __name__ == "__main__":
    unittest.main()
