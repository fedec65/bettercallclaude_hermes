from .commands import register_commands
from .skills import register_skills


def register(ctx):
    register_skills(ctx)
    register_commands(ctx)
