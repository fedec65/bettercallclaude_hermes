COMMAND_SKILLS = {
    "intl-legal": "intl-legal",
    "intl-jurisdiction": "intl-jurisdiction",
}


def register_commands(ctx):
    for command_name, skill_name in COMMAND_SKILLS.items():
        def handler(raw_args, skill=skill_name):
            return (
                f"The `{skill}` workflow is not available until M9.3. "
                "No legal analysis was performed."
            )

        ctx.register_command(
            command_name,
            handler=handler,
            description=f"M9.2 installation check for {skill_name}; not legal research.",
            args_hint="[question]",
        )
