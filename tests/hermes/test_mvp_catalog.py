import unittest
from pathlib import Path

from hermes_bcc.contracts import parse_contract_text
from hermes_bcc.registration import register


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ROLES = {
    "common-law-expert": "JurisdictionFinding",
    "mixed-systems-expert": "JurisdictionFinding",
    "islamic-law-influenced-expert": "JurisdictionFinding",
    "eu-supranational-expert": "JurisdictionFinding",
    "public-intl-arbitration-expert": "JurisdictionFinding",
    "intl-legal-drafter": "Deliverable",
    "legal-translator": "Deliverable",
    "compliance-officer": "JurisdictionFinding",
    "advocate": "AdversarialAssessment",
    "judicial-analyst": "AdversarialAssessment",
}
COMMANDS = {
    "intl-legal",
    "intl-jurisdiction",
    "intl-conflict",
    "intl-research",
    "intl-cite",
    "intl-coverage",
    "intl-doctor",
    "intl-privacy",
}


class Context:
    def __init__(self):
        self.skills = {}
        self.commands = {}
        self.injected = []

    def register_skill(self, name, path, description="", frontmatter=None):
        self.skills[name] = path

    def register_command(self, name, handler, **kwargs):
        self.commands[name] = handler

    def register_tool(self, *args, **kwargs):
        pass

    def register_hook(self, *args, **kwargs):
        pass

    def inject_message(self, content, **kwargs):
        self.injected.append(content)
        return True


class MvpCatalogTests(unittest.TestCase):
    def test_expanded_roles_register_and_examples_validate(self):
        context = Context()
        register(context)
        for skill_name, contract_name in ROLES.items():
            with self.subTest(skill=skill_name):
                self.assertIn(skill_name, context.skills)
                source = (
                    PROJECT_ROOT / "skills" / skill_name / "SKILL.md"
                ).read_text(encoding="utf-8")
                self.assertIn("Do NOT use", source)
                self.assertEqual(parse_contract_text(source)["contract"], contract_name)

    def test_all_native_commands_inject_selected_skill(self):
        context = Context()
        register(context)
        self.assertEqual(set(context.commands), COMMANDS)
        for command_name, handler in context.commands.items():
            with self.subTest(command=command_name):
                self.assertIsNone(handler("synthetic request"))
                self.assertIn(f'User invoked "{command_name}"', context.injected[-1])

    def test_country_packs_register_as_native_skills(self):
        context = Context()
        register(context)
        self.assertIn("pack-de", context.skills)
        self.assertTrue(context.skills["pack-de"].is_file())

    def test_islamic_role_separates_state_and_religious_principles(self):
        source = (
            PROJECT_ROOT / "skills" / "islamic-law-influenced-expert" / "SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertIn("state positive law", source)
        self.assertIn("religious principles", source)


if __name__ == "__main__":
    unittest.main()
