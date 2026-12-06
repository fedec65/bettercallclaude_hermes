from pathlib import Path


COMMAND_SKILLS = {
    "intl-legal": "intl-legal",
    "intl-jurisdiction": "intl-jurisdiction",
}


def skill_invocation(command_name, raw_args):
    skill_md = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / command_name
        / "SKILL.md"
    )
    return (
        f'[IMPORTANT: User invoked "{command_name}"; follow the loaded skill.]\n\n'
        f"{skill_md.read_text(encoding='utf-8')}\n\n"
        f"User input:\n{raw_args}"
    )


def register_commands(ctx):
    for command_name, skill_name in COMMAND_SKILLS.items():
        def handler(raw_args, context=ctx, command=command_name, skill=skill_name):
            if not raw_args.strip():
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
