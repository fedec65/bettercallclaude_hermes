from .commands import register_commands
from .contracts import register_contract_tool
from .delivery import register_delivery_guard
from .matter import register_matter_store
from .privacy import register_privacy_hook
from .research import register_research_tool
from .skills import register_skills
from .sources import register_source_selector


def register(ctx):
    register_skills(ctx)
    register_contract_tool(ctx)
    register_delivery_guard(ctx)
    register_matter_store(ctx)
    register_research_tool(ctx)
    register_source_selector(ctx)
    register_privacy_hook(ctx)
    register_commands(ctx)
