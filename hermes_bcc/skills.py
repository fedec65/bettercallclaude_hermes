from pathlib import Path

try:
    from hermes_yaml import safe_load
except ModuleNotFoundError:
    from yaml import safe_load


def read_frontmatter(skill_md):
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        return {}
    frontmatter = safe_load("\n".join(lines[1:lines.index("---", 1)]))
    return frontmatter if isinstance(frontmatter, dict) else {}


def register_skills(ctx):
    skills_root = Path(__file__).resolve().parent.parent / "skills"
    for skill_md in sorted(skills_root.glob("*/SKILL.md")):
        frontmatter = read_frontmatter(skill_md)
        ctx.register_skill(
            skill_md.parent.name,
            skill_md,
            frontmatter.get("description", ""),
            frontmatter,
        )
