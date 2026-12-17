---
name: github-auto-installer
description: Detects, downloads, and installs GitHub repositories as Claude Code plugins, skills, or MCP servers. Use when a user provides a GitHub repository URL and asks to inspect, install, or configure it.
---

# GitHub Auto Installer Skill

A reusable skill for Claude Code that automatically detects, downloads, and installs GitHub repositories as Claude Code plugins, skills, or MCP servers.

## Overview

This skill provides the `/gh-install` command that, when given a GitHub repository URL, will:

1. **Inspect the repository** - README, folder structure, manifests, and installation instructions
2. **Identify the package type** - Claude Code plugin, Agent Skill, MCP server, CLI tool, or other
3. **Determine the correct installation method** for that exact repository
4. **Install it in the correct location** so Claude can discover and use it
5. **Install required dependencies** (Node.js packages, Python packages, FFmpeg, etc.)
6. **Configure MCP servers** and required settings when applicable
7. **Handle Windows-specific installation requirements**
8. **Verify the installation** and confirm Claude can discover the installed skill/plugin
9. **Report** what was installed, where it was installed, and whether a restart is required

## Commands

### `/gh-install <github-repository-url>`

Installs a GitHub repository as a Claude Code plugin, skill, or MCP server.

**Example:**
```
/gh-install https://github.com/username/claude-plugin
/gh-install https://github.com/user/repository
```

## Detection Logic

The skill inspects repositories for these markers to determine type:

| Marker | Detected Type |
|--------|--------------|
| `.claude-code` manifest | `claude_code_plugin` |
| `MCP server` config | `mcp_server` |
| `skill/` directory with `SKILL.md` | `agent_skill` |
| `package.json` with Claude Code deps | `claude_code_plugin` |
| `requirements.txt` or `setup.py` | Python-based |
| `README.md` with install instructions | `generic` |

## Installation Targets

- **Claude Code plugins**: `C:\Users\<user>\claude-repos\plugins\`
- **Agent Skills**: `C:\Users\<user>\claude-repos\claude-skills\`
- **MCP servers**: `C:\Users\<user>\claude-repos\mcp-servers\` + MCP config
- **CLI tools**: `C:\Users\<user>\claude-repos\cli-tools\` + PATH config

## Dependencies

- Node.js (for Node.js-based plugins)
- Python (for Python-based skills)
- Git (for cloning repositories)
- FFmpeg (for media processing skills, optional)

## Windows-Specific Notes

- Use `git clone --depth 1` for faster cloning
- Install to `%APPDATA%\Claude\` or user's Claude skills directory
- Use `mklink` for symlinks when appropriate
- Respect Windows path limitations

## Internal API

### `window.cowork.callMcpTool("github-auto-installer", { url: "<repo-url>" })`

Can be called from other skills or artifacts to install a GitHub repository.

## Version

1.0.0