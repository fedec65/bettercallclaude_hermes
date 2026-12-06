from .commands import register_commands
from .contracts import register_contract_tool
from .privacy import register_privacy_hook
from .skills import register_skills


def register(ctx):
    register_skills(ctx)
    register_contract_tool(ctx)
    register_privacy_hook(ctx)
    register_commands(ctx)
