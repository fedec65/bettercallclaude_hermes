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
    package_root = Path(__file__).resolve().parent.parent
    skill_files = [
        *(package_root / "skills").glob("*/SKILL.md"),
        *(package_root / "packs").glob("*/SKILL.md"),
    ]
    for skill_md in sorted(skill_files):
        frontmatter = read_frontmatter(skill_md)
        ctx.register_skill(
            frontmatter.get("name", skill_md.parent.name),
            skill_md,
            frontmatter.get("description", ""),
            frontmatter,
        )
