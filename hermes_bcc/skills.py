from pathlib import Path


def register_skills(ctx):
    skills_root = Path(__file__).resolve().parent.parent / "skills"
    for skill_md in sorted(skills_root.glob("*/SKILL.md")):
        ctx.register_skill(skill_md.parent.name, skill_md)
