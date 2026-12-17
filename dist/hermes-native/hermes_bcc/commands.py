from pathlib import Path


COMMAND_SKILLS = {
    "intl-legal": "intl-legal",
    "intl-jurisdiction": "intl-jurisdiction",
    "intl-conflict": "intl-conflict",
    "intl-research": "intl-research",
    "intl-compare": "intl-compare",
    "intl-draft": "intl-draft",
    "intl-horizon": "intl-horizon",
    "intl-cite": "intl-cite",
    "intl-coverage": "intl-coverage",
    "intl-doctor": "intl-doctor",
    "intl-privacy": "intl-privacy",
    "intl-matter": "intl-matter",
    "intl-supervise": "intl-supervise",
}


def skill_invocation(command_name, raw_args):
    skill_md = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / command_name
        / "SKILL.md"
    )
    invocation = (
        f'[IMPORTANT: User invoked "{command_name}"; follow the loaded skill.]\n\n'
        f"{skill_md.read_text(encoding='utf-8')}\n\n"
        f"User input:\n{raw_args}"
    )
    if command_name == "intl-legal" and raw_args.strip() == "--fixture uc2":
        fixture = (
            Path(__file__).resolve().parent.parent / "fixtures" / "uc2" / "pipeline.json"
        )
        invocation += (
            "\n\n[User explicitly requested the bundled UC2 fixture. "
            "Use only the following packaged fixture data.]\n\n"
            f"{fixture.read_text(encoding='utf-8')}"
        )
    return invocation


def register_commands(ctx):
    for command_name, skill_name in COMMAND_SKILLS.items():
        def handler(raw_args, context=ctx, command=command_name, skill=skill_name):
            if not raw_args.strip() and command not in {"intl-doctor", "intl-privacy"}:
                return f"Usage: /{command} <question>"
            if context.inject_message(skill_invocation(command, raw_args)):
                return None
            return (
                "Direct command injection is unavailable in this host session. "
                f"Ask the agent to use `skill_view(\"bettercallclaude-international:{skill}\")` "
                "and follow that skill with your question. No legal analysis was performed."
            )

        ctx.register_command(
            command_name,
            handler=handler,
            description=f"International intake and jurisdiction routing with {skill_name}; no legal research.",
            args_hint="<question>",
        )
