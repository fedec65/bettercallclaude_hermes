from .commands import register_commands
from .contracts import register_contract_tool
from .skills import register_skills


def register(ctx):
    register_skills(ctx)
    register_contract_tool(ctx)
    register_commands(ctx)
