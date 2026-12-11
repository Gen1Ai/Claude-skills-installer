# GitHub Auto Installer — CLAUDE.md

This skill automatically detects, downloads, and installs GitHub repositories as Claude Code plugins, skills, or MCP servers.

## What this skill does

Whenever a GitHub repository URL is provided, this skill will:

1. Inspect the repository (README, folder structure, manifests, installation instructions)
2. Identify the package type (Claude Code plugin, Agent Skill, MCP server, CLI tool, or other)
3. Determine the correct installation method for that exact repository
4. Install it in the correct location so Claude can discover and use it
5. Install required dependencies (Node.js packages, Python packages, FFmpeg, etc.)
6. Configure MCP servers and required settings when applicable
7. Handle Windows-specific installation requirements
8. Verify the installation and confirm Claude can discover the installed skill/plugin
9. Report what was installed, where it was installed, and whether a restart is required

## Skill entry point

Run via: `/gh-install <github-repository-url>`

Or as a Claude Code command: `@github-auto-installer <github-repository-url>`

## Detection logic

The skill inspects repositories for these markers:

| Marker | Type |
|--------|------|
| `.claude-code` manifest | Claude Code plugin |
| `MCP server` config | MCP server |
| `skill/` directory with `SKILL.md` | Agent Skill |
| `package.json` with Claude Code deps | Claude Code plugin |
| `requirements.txt` or `setup.py` | Python-based |
| `README.md` with install instructions | Custom/other |

## Installation targets

- **Claude Code plugins**: `C:\Users\ahnah\claude-repos\plugins\`
- **Agent Skills**: `C:\Users\ahnah\claude-repos\claude-skills\`
- **MCP servers**: `C:\Users\ahnah\claude-repos\mcp-servers\` + MCP config
- **CLI tools**: `C:\Users\ahnah\claude-repos\cli-tools\` + PATH config

## Dependencies

- Node.js (for Node.js-based plugins)
- Python (for Python-based skills)
- FFmpeg (for media processing skills)
- Git (for cloning repositories)

## Windows-specific notes

- Use `git clone --depth 1` for faster cloning
- Install to `%APPDATA%\Claude\` or user's Claude skills directory
- Use `mklink` for symlinks when appropriate
- Respect Windows path limitations (8.3 characters, etc.)