# GitHub Auto Installer

A reusable Claude Code skill that automatically detects, downloads, and installs GitHub repositories as Claude Code plugins, skills, or MCP servers.

## What it does

Whenever you provide a GitHub repository URL, this skill will:

1. **Inspect the repository** - README, folder structure, manifests, and installation instructions
2. **Identify the package type** - Claude Code plugin, Agent Skill, MCP server, CLI tool, or other
3. **Determine the correct installation method** for that exact repository
4. **Install it in the correct location** so Claude can discover and use it
5. **Install required dependencies** (Node.js packages, Python packages, FFmpeg, etc.)
6. **Configure MCP servers** and required settings when applicable
7. **Handle Windows-specific installation requirements**
8. **Verify the installation** and confirm Claude can discover the installed skill/plugin
9. **Report** what was installed, where it was installed, and whether a restart is required

## Installation

```bash
# Clone or copy this skill to your Claude skills directory
cp -r /path/to/github-auto-installer C:\Users\ahnah\claude-repos\claude-skills\github-auto-installer
```

Then restart Claude Code, or run:
```bash
/gh-install <github-repository-url>
```

## Usage

```bash
/gh-install https://github.com/username/repository
/gh-install https://github.com/user/claude-plugin
/gh-install https://github.com/user/claude-skill
```

The skill will auto-detect the repository type and install it appropriately.

## Supported Repository Types

- **Claude Code plugins** - `.claude-code` or plugin manifests
- **Agent Skills** - Skills following the Claude Code skill format
- **MCP servers** - Model Context Protocol servers
- **CLI tools** - Command-line tools that extend Claude Code
- **Custom packages** - Any repository with clear installation instructions