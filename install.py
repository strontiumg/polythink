#!/usr/bin/env python3
"""Install PolyThink V14 into Claude Code, Codex, Antigravity, Gemini CLI, GitHub Copilot, OpenCode, Cursor, Grok Build, or portable Agent Skills hosts."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

PLATFORMS = ("auto", "all", "claude-code", "codex", "antigravity", "opencode", "cursor", "grok", "gemini-cli", "github-copilot", "generic")


def assert_safe_destination(destination: Path, trusted_root: Path) -> None:
    """Reject symlinked ancestors and symlinks inside an existing install tree."""
    root = trusted_root.resolve()
    try:
        relative = destination.absolute().relative_to(root)
    except ValueError as error:
        raise ValueError(f"Installation path is outside its selected root: {destination}") from error
    candidate = root
    for part in relative.parts:
        candidate /= part
        if candidate.is_symlink():
            raise ValueError(f"Refusing symlinked installation path: {candidate}")
    if destination.is_dir():
        for child in destination.rglob("*"):
            if child.is_symlink():
                raise ValueError(f"Refusing symlink inside installation tree: {child}")

def copy_tree(source: Path, destination: Path, force: bool, trusted_root: Path) -> None:
    assert_safe_destination(destination, trusted_root)
    if not source.exists():
        raise FileNotFoundError(f"Package source is missing: {source}")
    if destination.exists():
        if not force:
            raise FileExistsError(f"Destination already exists: {destination}\nUse --force only after reviewing the existing installation.")
        shutil.rmtree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".pytest_cache"))


def sync_tree(source: Path, destination: Path, force: bool, trusted_root: Path) -> None:
    """Update package-managed shared files without deleting user-added files.

    This lets a user install another adapter later without `--force`. Existing
    user routing config such as models.json is not part of the source tree and
    is therefore preserved. With --force, only the named destination is reset.
    """
    assert_safe_destination(destination, trusted_root)
    if not source.exists():
        raise FileNotFoundError(f"Package source is missing: {source}")
    if force and destination.exists():
        shutil.rmtree(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source,
        destination,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", ".pytest_cache"),
    )


def parse_agent(source: Path) -> tuple[str, str, str]:
    raw = source.read_text(encoding="utf-8")
    front, body = "", raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            front, body = parts[1], parts[2].strip()
    name = source.stem
    description = f"PolyThink specialist profile: {name}"
    for line in front.splitlines():
        if line.startswith("name:"):
            name = line.split(":", 1)[1].strip().strip("'\"")
        elif line.startswith("description:"):
            description = line.split(":", 1)[1].strip().strip("'\"")
    return name, description, body


def install_agents(source_dir: Path, destination: Path, platform: str, force: bool, trusted_root: Path) -> int:
    assert_safe_destination(destination, trusted_root)
    files = sorted(source_dir.glob("*.md"))
    if len(files) != 25:
        raise RuntimeError(f"Expected 25 agent profiles, found {len(files)}")
    suffix = ".toml" if platform == "codex" else ".agent.md" if platform == "github-copilot" else ".md"
    conflicts = [destination / (f.stem + suffix) for f in files]
    existing = [p for p in conflicts if p.exists()]
    if existing and not force:
        raise FileExistsError("Agent profile conflicts:\n" + "\n".join(map(str, existing)) + "\nUse --force after reviewing the files.")
    destination.mkdir(parents=True, exist_ok=True)
    for src in files:
        name, description, body = parse_agent(src)
        if platform == "claude-code":
            content = f"---\nname: {json.dumps(name, ensure_ascii=False)}\ndescription: {json.dumps(description, ensure_ascii=False)}\nmodel: inherit\n---\n\n{body}\n"
            (destination / f"{src.stem}.md").write_text(content, encoding="utf-8")
        elif platform == "codex":
            # JSON string escaping is compatible with TOML basic strings.
            instructions = json.dumps(body, ensure_ascii=False)
            content = f"name = {json.dumps(name)}\ndescription = {json.dumps(description)}\ndeveloper_instructions = {instructions}\n"
            (destination / f"{src.stem}.toml").write_text(content, encoding="utf-8")
        elif platform == "opencode":
            content = f"---\ndescription: {json.dumps(description)}\nmode: subagent\n---\n\n{body}\n"
            (destination / f"{src.stem}.md").write_text(content, encoding="utf-8")
        elif platform in ("cursor", "grok", "github-copilot"):
            content = f"---\nname: {json.dumps(name, ensure_ascii=False)}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n\n{body}\n"
            (destination / (f"{src.stem}.agent.md" if platform == "github-copilot" else f"{src.stem}.md")).write_text(content, encoding="utf-8")
        elif platform == "gemini-cli":
            content = f"---\nname: {json.dumps(name, ensure_ascii=False)}\ndescription: {json.dumps(description, ensure_ascii=False)}\nkind: local\n---\n\n{body}\n"
            (destination / f"{src.stem}.md").write_text(content, encoding="utf-8")
        elif platform == "antigravity":
            shutil.copy2(src, destination / src.name)
        else:
            raise ValueError(f"Unsupported native agent format: {platform}")
    return len(files)


def detected_platforms(root: Path) -> list[str]:
    found: list[str] = []
    if (root / ".claude").exists():
        found.append("claude-code")
    if (root / ".codex").exists():
        found.append("codex")
    if (root / "GEMINI.md").exists() or (root / ".agents" / "agents").exists():
        found.append("antigravity")
    if (root / ".opencode").exists() or (root / "opencode.json").exists():
        found.append("opencode")
    if (root / ".cursor").exists():
        found.append("cursor")
    if (root / ".grok").exists():
        found.append("grok")
    if any((root / ".gemini" / item).exists() for item in ("agents", "skills", "settings.json")):
        found.append("gemini-cli")
    if any((root / ".github" / item).exists() for item in ("agents", "skills", "copilot-instructions.md")):
        found.append("github-copilot")
    return found or ["generic"]


def destinations(root: Path, home: Path, scope: str, platform: str) -> tuple[Path, Path]:
    if platform == "claude-code":
        base = root / ".claude" if scope == "workspace" else home / ".claude"
        return base / "skills" / "polythink", base / "agents"
    if platform == "codex":
        skill_base = root / ".agents" if scope == "workspace" else home / ".agents"
        agent_base = root / ".codex" if scope == "workspace" else home / ".codex"
        return skill_base / "skills" / "polythink", agent_base / "agents"
    if platform == "antigravity":
        base = root / ".agents" if scope == "workspace" else home / ".gemini" / "config"
        return base / "skills" / "polythink", base / "agents"
    if platform == "opencode":
        base = root / ".opencode" if scope == "workspace" else home / ".config" / "opencode"
        return base / "skills" / "polythink", base / "agents"
    if platform == "generic":
        base = root / ".agents" if scope == "workspace" else home / ".agents"
        return base / "skills" / "polythink", root / ".polythink" / "portable-agents"
    if platform == "cursor":
        skill_base = root / ".agents" if scope == "workspace" else home / ".agents"
        agent_base = root / ".cursor" if scope == "workspace" else home / ".cursor"
        return skill_base / "skills" / "polythink", agent_base / "agents"
    if platform == "grok":
        skill_base = root / ".agents" if scope == "workspace" else home / ".agents"
        agent_base = root / ".cursor" if scope == "workspace" else home / ".cursor"
        return skill_base / "skills" / "polythink", agent_base / "agents"
    if platform == "gemini-cli":
        base = root / ".gemini" if scope == "workspace" else home / ".gemini"
        return base / "skills" / "polythink", base / "agents"
    if platform == "github-copilot":
        if scope == "workspace":
            base = root / ".github"
            return base / "skills" / "polythink", base / "agents"
        base = home / ".copilot"
        return base / "skills" / "polythink", base / "agents"
    raise ValueError(platform)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", choices=PLATFORMS, default="auto", help="Target platform or 'all' for every supported local adapter")
    parser.add_argument("--scope", choices=("workspace", "global"), default="workspace")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Workspace root (workspace scope only)")
    parser.add_argument("--force", action="store_true", help="Replace named PolyThink destinations")
    args = parser.parse_args()

    package = Path(__file__).resolve().parent
    home = Path.home().resolve()
    root = args.root.expanduser().resolve() if args.scope == "workspace" else home
    if args.scope == "workspace" and (not root.exists() or not root.is_dir()):
        raise ValueError(f"Workspace root is not a directory: {root}")

    if args.platform == "auto":
        targets = detected_platforms(root) if args.scope == "workspace" else ["claude-code", "codex", "antigravity", "opencode", "cursor", "grok", "gemini-cli", "github-copilot"]
    elif args.platform == "all":
        targets = ["claude-code", "codex", "antigravity", "opencode", "cursor", "grok", "gemini-cli", "github-copilot"]
    else:
        targets = [args.platform]

    installed: list[str] = []
    # The Agent Skills standard path is shared by Codex, Antigravity, and generic skill hosts.
    shared_skill_dest: Path | None = None
    shared_agent_destinations: set[Path] = set()
    for platform in targets:
        skill_dest, agents_dest = destinations(root, home, args.scope, platform)
        shared_skill_platforms = ("codex", "antigravity", "generic", "cursor", "grok")
        if platform in shared_skill_platforms:
            if shared_skill_dest == skill_dest:
                pass
            elif skill_dest.exists():
                # A compatible host may already have installed this same portable skill.
                sync_tree(package / "skill", skill_dest, args.force, root)
            else:
                copy_tree(package / "skill", skill_dest, args.force, root)
            shared_skill_dest = skill_dest
        else:
            copy_tree(package / "skill", skill_dest, args.force, root)

        if platform in ("claude-code", "codex", "antigravity", "opencode", "cursor", "grok", "gemini-cli", "github-copilot"):
            if platform in ("cursor", "grok"):
                expected_suffix = ".md"
                expected_profiles = [agents_dest / f"{src.stem}{expected_suffix}" for src in sorted((package / "agents").glob("*.md"))]
                already_installed = not args.force and bool(expected_profiles) and all(item.is_file() for item in expected_profiles)
                if agents_dest in shared_agent_destinations or already_installed:
                    count = len(expected_profiles)
                else:
                    count = install_agents(package / "agents", agents_dest, platform, args.force, root)
                shared_agent_destinations.add(agents_dest)
            else:
                count = install_agents(package / "agents", agents_dest, platform, args.force, root)
            installed.append(f"{platform}: skill={skill_dest}; agents={agents_dest} ({count} profiles)")
            if platform == "grok":
                grok_terminal_agents = (root / ".grok" / "agents") if args.scope == "workspace" else (home / ".grok" / "agents")
                grok_terminal_skill = (root / ".grok" / "skills" / "polythink") if args.scope == "workspace" else (home / ".grok" / "skills" / "polythink")
                install_agents(package / "agents", grok_terminal_agents, "grok", args.force, root)
                copy_tree(package / "skill", grok_terminal_skill, args.force, root)
                grok_pack = (root / ".polythink" / "grok-pack") if args.scope == "workspace" else (home / ".polythink" / "grok-pack")
                copy_tree(package / "grok", grok_pack, args.force, root)
                installed.append(f"grok: Terminal UI skill={grok_terminal_skill}; agents={grok_terminal_agents}; manual chat pack={grok_pack}")
        else:
            copy_tree(package / "agents", agents_dest, args.force, root)
            installed.append(f"generic Agent Skills: skill={skill_dest}; agent cards={agents_dest}")

    # Keep canonical Markdown role cards beside the universal runtime. The API runner
    # reads these profiles regardless of which native host adapter was installed.
    common_root = (root / ".polythink") if args.scope == "workspace" else (home / ".polythink")
    canonical_agents_dest = common_root / "agents"
    sync_tree(package / "agents", canonical_agents_dest, args.force, root)
    manual_chat_dest = common_root / "manual-chat"
    sync_tree(package / "manual-chat", manual_chat_dest, args.force, root)

    # Copy the provider-neutral runtime once per installation scope.
    legacy_sdk_dest = common_root / "sdk_runtime"
    sync_tree(package / "sdk_runtime", legacy_sdk_dest, args.force, root)

    runtime_dest = common_root / "universal_runtime"
    user_models_config = runtime_dest / "models.json"
    saved_models_config = user_models_config.read_bytes() if user_models_config.is_file() else None
    sync_tree(package / "universal_runtime", runtime_dest, args.force, root)
    if saved_models_config is not None:
        (runtime_dest / "models.json").write_bytes(saved_models_config)
    example_dest = runtime_dest / "models.example.json"
    if not example_dest.exists():
        shutil.copy2(package / "universal_runtime" / "models.example.json", example_dest)

    integration_dest = common_root / "integrations"
    sync_tree(package / "integrations", integration_dest, args.force, root)

    print("PolyThink V14 installation complete.")
    print(f"Scope: {args.scope}")
    for line in installed:
        print(f"- {line}")
    print(f"Canonical 25 role cards: {canonical_agents_dest}")
    print(f"Manual chat pack: {manual_chat_dest}")
    print(f"Legacy Antigravity SDK runtime: {legacy_sdk_dest}")
    print(f"Universal API runtime: {runtime_dest}")
    print(f"Platform notes: {integration_dest}")
    if "claude-code" in targets:
        print("Claude Code: invoke /polythink or ask Claude to use the PolyThink skill.")
    if "codex" in targets:
        print("Codex: ask Codex to use the polythink skill and delegate to the pt-* agents.")
    if "antigravity" in targets:
        print("Antigravity: invoke /polythink; custom agents are in .agents/agents.")
    if "opencode" in targets:
        print("OpenCode: ask the primary agent to use the polythink skill and launch the pt-* subagents.")
    if "cursor" in targets:
        print("Cursor: invoke /polythink; custom subagents are in .cursor/agents.")
    if "grok" in targets:
        print("Grok Build: Agents Window uses .agents/skills and .cursor/agents; Terminal UI uses .grok/skills and .grok/agents. Standard Grok chat: follow the installed manual prompt pack.")
    if "gemini-cli" in targets:
        print("Gemini CLI: use /polythink; skills are in .gemini/skills and specialist agents in .gemini/agents.")
    if "github-copilot" in targets:
        print("GitHub Copilot: skills are in .github/skills and custom agents in .github/agents (global scope uses ~/.copilot).")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except FileExistsError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
