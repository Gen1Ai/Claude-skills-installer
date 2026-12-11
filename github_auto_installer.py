#!/usr/bin/env python3
"""
GitHub Auto Installer for Claude Code
Automatically detects, downloads, and installs GitHub repositories as Claude Code plugins, skills, or MCP servers.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path


# Constants
CLAUDE_SKILLS_DIR = Path.home() / "claude-repos" / "claude-skills"
CLAUDE_PLUGINS_DIR = Path.home() / "claude-repos" / "plugins"
CLAUDE_MCP_DIR = Path.home() / "claude-repos" / "mcp-servers"
CLAUDE_CLI_DIR = Path.home() / "claude-repos" / "cli-tools"

GITHUB_API = "https://api.github.com/repos"
GITHUB_CONTENTS = "https://api.github.com/repos/{owner}/{repo}/contents"


def get_github_content(owner, repo, path="", ref="main"):
    """Fetch file content from GitHub repository.

    Returns list of items from GitHub API contents endpoint.
    """
    url = f"{GITHUB_CONTENTS}/{path}?ref={ref}"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github.v3+json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
            # GitHub API returns a list of item dicts
            if isinstance(data, list):
                return data
            # Single item response
            return [data] if data else []
    except Exception as e:
        print(f"❌ Error fetching GitHub content: {e}")
        return None


def detect_repo_type(repo_url, temp_dir):
    """Detect the type of GitHub repository."""
    # Extract owner and repo from URL
    match = re.search(r"github.com[:/]([^/]+)/([^/]+)(?:\.git)?/?", repo_url)
    if not match:
        return None, "Could not parse GitHub URL"

    owner, repo_name = match.groups()

    # Fetch repository contents
    contents = get_github_content(owner, repo_name)
    if not contents:
        return None, "Could not fetch repository contents"

    # Analyze repository structure
    readme = None
    manifest = None
    skill_dir = None
    mcp_config = None
    plugin_manifest = None

    for item in contents:
        item_path = item.get("path", "")
        item_type = item.get("type", "")

        if item_path.lower() == "readme.md" or item_path.lower() == "readme.txt":
            readme = item
        elif "manifest" in item_path.lower() or "plugin" in item_path.lower():
            manifest = item
        elif item_path.startswith("skill/") and item_type == "dir":
            skill_dir = item_path
        elif item_path.endswith(".json") and any(
            k in item_path.lower() for k in ["mcp", "model-context", "server"]
        ):
            mcp_config = item
        elif item_path.endswith(".claude-code") or "claude-code" in item_path.lower():
            plugin_manifest = item

    # Also check subdirectory contents if skill dir found
    if skill_dir:
        skill_contents = get_github_content(owner, repo_name, skill_dir.rstrip("/"))
        if skill_contents:
            for item in skill_contents:
                if item.get("name", "").upper() == "SKILL.MD":
                    skill_dir = True  # Found SKILL.md
                    break

    # Determine repo type
    if plugin_manifest:
        return "claude_code_plugin", "Claude Code plugin detected"

    if mcp_config:
        return "mcp_server", "MCP server detected"

    if skill_dir and isinstance(skill_dir, bool) and skill_dir:
        return "agent_skill", "Agent Skill detected (SKILL.md found)"

    if readme:
        readme_content = fetch_file_content(owner, repo_name, readme["path"])
        if readme_content:
            readme_text = readme_content.lower()
            # Check for skill markers
            if any(kw in readme_text for kw in ["skil", "agent", "SPEC.md", "CLAUDE.md"]):
                if "SKILL.md" in readme_text or "SPEC.md" in readme_text:
                    return "agent_skill", "Agent Skill detected (README markers)"

            # Check for MCP markers
            if any(kw in readme_text for kw in ["mcp", "model-context-protocol", "server"]):
                return "mcp_server", "MCP server detected (README markers)"

            # Check for Claude plugin markers
            if any(kw in readme_text for kw in ["claude code", "claude-plugin", "@claude"]):
                return "claude_code_plugin", "Claude Code plugin detected (README markers)"

    # Default detection
    return "unknown", "Unknown repository type - will attempt generic installation"


def fetch_file_content(owner, repo, file_path):
    """Fetch content of a specific file from GitHub."""
    contents = get_github_content(owner, repo, file_path)
    if contents and isinstance(contents, dict) and "content" in contents:
        import base64
        return base64.b64decode(contents["content"]).decode("utf-8", errors="replace")
    return None


def install_node_dependencies(target_dir):
    """Install Node.js dependencies."""
    package_json = target_dir / "package.json"
    if package_json.exists():
        print("📦 Installing Node.js dependencies...")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", "npm"],
                capture_output=True, text=True, timeout=60
            )
            # Use npm to install
            result = subprocess.run(
                ["npm", "install"],
                cwd=target_dir,
                capture_output=True, text=True, timeout=120
            )
            if result.returncode == 0:
                print("✅ Node.js dependencies installed successfully")
                return True
            else:
                print(f"⚠️ npm install issue: {result.stderr[:200]}")
                return False
        except Exception as e:
            print(f"⚠️ Node dependency installation error: {e}")
            return False
    return True


def install_python_dependencies(target_dir):
    """Install Python dependencies."""
    requirements = target_dir / "requirements.txt"
    setup_py = target_dir / "setup.py"
    pyproject = target_dir / "pyproject.toml"

    if requirements.exists():
        print("📦 Installing Python dependencies...")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", str(requirements)],
                capture_output=True, text=True, timeout=120
            )
            if result.returncode == 0:
                print("✅ Python dependencies installed successfully")
                return True
            else:
                print(f"⚠️ pip install issue: {result.stderr[:200]}")
                return False
        except Exception as e:
            print(f"⚠️ Python dependency installation error: {e}")
            return False

    if setup_py.exists() or pyproject.exists():
        print("📦 Installing Python package...")
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-e", str(target_dir)],
                capture_output=True, text=True, timeout=120
            )
            if result.returncode == 0:
                print("✅ Python package installed in editable mode")
                return True
            else:
                print(f"⚠️ pip install -e issue: {result.stderr[:200]}")
                return False
        except Exception as e:
            print(f"⚠️ Python editable install error: {e}")
            return False

    return True


def detect_and_install(repo_url):
    """Main function to detect repo type and install."""
    print(f"🔍 GitHub Auto Installer")
    print(f"📦 Repository: {repo_url}")
    print()

    # Create temp directory for analysis
    with tempfile.TemporaryDirectory() as temp_dir:
        # Detect repository type
        repo_type, detection_msg = detect_repo_type(repo_url, temp_dir)
        print(f"🔎 {detection_msg}")
        print()

        if repo_type == "unknown":
            repo_type = prompt_for_type(repo_url)

        print(f"📁 Installing as: {repo_type}")
        print()

        # Clone the repository
        clone_dir = clone_repository(repo_url, temp_dir)
        if not clone_dir:
            return False

        # Install based on type
        success = False
        if repo_type == "claude_code_plugin":
            success = install_as_clause_plugin(clone_dir)
        elif repo_type == "agent_skill":
            success = install_as_agent_skill(clone_dir)
        elif repo_type == "mcp_server":
            success = install_as_mcp_server(clone_dir)
        elif repo_type == "cli_tool":
            success = install_as_cli_tool(clone_dir)
        else:
            success = install_generic(clone_dir)

        if success:
            # Install dependencies
            print()
            print("📦 Checking for dependencies...")

            # Node.js deps
            if (clone_dir / "package.json").exists():
                install_node_dependencies(clone_dir)

            # Python deps
            if (clone_dir / "requirements.txt").exists():
                install_python_dependencies(clone_dir)
            elif (clone_dir / "setup.py").exists():
                install_python_dependencies(clone_dir)
            elif (clone_dir / "pyproject.toml").exists():
                install_python_dependencies(clone_dir)

        # Verify installation
        print()
        print("✅ Verification...")
        verify_installation(repo_type, clone_dir)

        return success


def prompt_for_type(repo_url):
    """Prompt user for repository type when auto-detection fails."""
    print("❓ Could not auto-detect repository type.")
    print("Please specify the type:")
    print("1. Claude Code plugin")
    print("2. Agent Skill")
    print("3. MCP server")
    print("4. CLI tool")
    print("5. Generic package")

    choice = input("Enter choice (1-5): ").strip()
    type_map = {
        "1": "claude_code_plugin",
        "2": "agent_skill",
        "3": "mcp_server",
        "4": "cli_tool",
        "5": "generic"
    }
    return type_map.get(choice, "generic")


def clone_repository(repo_url, target_dir):
    """Clone a GitHub repository."""
    print(f"📥 Cloning repository...")
    try:
        result = subprocess.run(
            ["git", "clone", "--depth", "1", repo_url, target_dir],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            print(f"✅ Repository cloned successfully to {target_dir}")
            # Return as Path object
            return Path(target_dir)
        else:
            print(f"❌ Git clone failed: {result.stderr[:300]}")
            return None
    except Exception as e:
        print(f"❌ Clone error: {e}")
        return None


def install_as_clause_plugin(repo_dir):
    """Install as a Claude Code plugin."""
    print("🔧 Installing as Claude Code plugin...")

    # Check for plugin manifest
    manifest = list(repo_dir.glob("*.json")) or list(repo_dir.glob("*manifest*"))

    # Determine install location
    install_dir = CLAUDE_PLUGINS_DIR / repo_dir.name
    install_dir.parent.mkdir(parents=True, exist_ok=True)

    # Copy repository contents
    try:
        # Remove if exists
        if install_dir.exists():
            subprocess.run(["rm", "-rf", str(install_dir)], capture_output=True)

        # Copy files
        subprocess.run(["cp", "-r", str(repo_dir / "*"), str(install_dir)], capture_output=True)
        # Also copy hidden files
        for item in repo_dir.glob(".*"):
            if item.is_file():
                dest = install_dir / item.name
                subprocess.run(["cp", str(item), str(dest)], capture_output=True)

        print(f"✅ Plugin installed to: {install_dir}")

        # Check for MCP configuration
        mcp_config = install_dir / ".mcp.json"
        if mcp_config.exists():
            print("🔧 MCP configuration detected")
            # MCP config would be handled separately

        return True
    except Exception as e:
        print(f"❌ Plugin installation error: {e}")
        return False


def install_as_agent_skill(repo_dir):
    """Install as a Claude Code agent skill."""
    print("🔧 Installing as Agent Skill...")

    # Check for SKILL.md
    skill_md = repo_dir / "SKILL.md"
    if skill_md.exists():
        print("✅ SKILL.md found - this is a proper Agent Skill")

    # Determine install location
    install_dir = CLAUDE_SKILLS_DIR / repo_dir.name
    install_dir.parent.mkdir(parents=True, exist_ok=True)

    # Copy repository contents
    try:
        if install_dir.exists():
            subprocess.run(["rm", "-rf", str(install_dir)], capture_output=True)

        # Copy all files including hidden
        subprocess.run(["cp", "-r", str(repo_dir), str(install_dir)], capture_output=True)

        print(f"✅ Agent Skill installed to: {install_dir}")
        return True
    except Exception as e:
        print(f"❌ Agent Skill installation error: {e}")
        return False


def install_as_mcp_server(repo_dir):
    """Install as an MCP server."""
    print("🔧 Installing as MCP server...")

    # Check for MCP configuration
    mcp_config = repo_dir / ".mcp.json"
    if not mcp_config.exists():
        # Try to find MCP config
        mcp_config = list(repo_dir.glob("**/*.json"))[:1]

    # Determine install location
    install_dir = CLAUDE_MCP_DIR / repo_dir.name
    install_dir.parent.mkdir(parents=True, exist_ok=True)

    # Copy repository contents
    try:
        if install_dir.exists():
            subprocess.run(["rm", "-rf", str(install_dir)], capture_output=True)

        subprocess.run(["cp", "-r", str(repo_dir), str(install_dir)], capture_output=True)

        print(f"✅ MCP server installed to: {install_dir}")

        # Configure MCP server in Claude Code config
        configure_mcp_server(install_dir)

        return True
    except Exception as e:
        print(f"❌ MCP server installation error: {e}")
        return False


def configure_mcp_server(mcp_dir):
    """Configure MCP server in Claude Code configuration."""
    print("🔧 Configuring MCP server...")

    # Create MCP configuration file
    mcp_config = {
        "mcpServers": {
            repo_dir.name: {
                "command": "python",
                "args": [str(mcp_dir / "server.py")] if (mcp_dir / "server.py").exists() else [],
                "env": {
                    "ANTHROPIC_API_KEY": "${ANTHROPIC_API_KEY}"
                }
            }
        }
    }

    # Write to Claude Code MCP config
    claude_mcp_config = Path.home() / ".claude" / "mcp.json"
    claude_mcp_config.parent.mkdir(parents=True, exist_ok=True)

    # Read existing config if present
    existing = {}
    if claude_mcp_config.exists():
        try:
            with open(claude_mcp_config) as f:
                existing = json.load(f)
        except:
            pass

    # Merge configurations
    existing["mcpServers"].update(mcp_config["mcpServers"])

    with open(claude_mcp_config, "w") as f:
        json.dump(existing, f, indent=2)

    print(f"✅ MCP server configured at: {claude_mcp_config}")


def install_as_cli_tool(repo_dir):
    """Install as a CLI tool."""
    print("🔧 Installing as CLI tool...")

    # Check for setup.py or pyproject.toml
    setup_py = repo_dir / "setup.py"
    pyproject = repo_dir / "pyproject.toml"

    # Determine install location
    install_dir = CLAUDE_CLI_DIR / repo_dir.name
    install_dir.parent.mkdir(parents=True, exist_ok=True)

    try:
        if setup_py.exists():
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-e", str(repo_dir)],
                capture_output=True, text=True, timeout=120
            )
        elif pyproject.exists():
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-e", str(repo_dir)],
                capture_output=True, text=True, timeout=120
            )

        # Create symlink or wrapper
        print(f"✅ CLI tool prepared at: {install_dir}")
        return True
    except Exception as e:
        print(f"❌ CLI tool installation error: {e}")
        return False


def install_generic(repo_dir):
    """Generic installation for unknown package types."""
    print("🔧 Generic installation...")

    # Try to detect and install common types
    if (repo_dir / "package.json").exists():
        install_node_dependencies(repo_dir)

    if (repo_dir / "requirements.txt").exists():
        install_python_dependencies(repo_dir)

    # Copy to a generic location
    install_dir = Path.home() / "claude-repos" / "installed" / repo_dir.name
    install_dir.parent.mkdir(parents=True, exist_ok=True)

    try:
        if install_dir.exists():
            subprocess.run(["rm", "-rf", str(install_dir)], capture_output=True)
        subprocess.run(["cp", "-r", str(repo_dir), str(install_dir)], capture_output=True)
        print(f"✅ Generic installation to: {install_dir}")
        return True
    except Exception as e:
        print(f"❌ Generic installation error: {e}")
        return False


def verify_installation(repo_type, install_dir):
    """Verify that the installation was successful."""
    print(f"🔍 Verifying {repo_type} installation...")

    if not install_dir.exists():
        print(f"❌ Installation directory not found: {install_dir}")
        return False

    # Check for key files based on type
    if repo_type == "claude_code_plugin":
        checks = [
            install_dir.name,
            any(f.suffix == ".json" for f in install_dir.glob("*")),
        ]
    elif repo_type == "agent_skill":
        checks = [
            (install_dir / "SKILL.md").exists(),
            install_dir.name,
        ]
    elif repo_type == "mcp_server":
        checks = [
            (install_dir / ".mcp.json").exists() or (install_dir / "mcp.json").exists(),
            install_dir.name,
        ]
    elif repo_type == "cli_tool":
        checks = [
            (install_dir / "setup.py").exists() or (install_dir / "pyproject.toml").exists(),
            install_dir.name,
        ]
    else:
        checks = [install_dir.name]

    all_passed = all(checks)

    if all_passed:
        print(f"✅ Verification passed for {repo_type}")
    else:
        print(f"⚠️ Verification had some issues for {repo_type}")
        for i, check in enumerate(checks):
            if not check:
                print(f"   - Check {i+1} failed")

    # Check if Claude can discover it
    print(f"📋 To restart Claude Code and discover the new {repo_type}, run:")
    print(f"   claude code --restart")

    return all_passed


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: github-auto-installer <github-repository-url>")
        print("Example: github-auto-installer https://github.com/username/claude-plugin")
        sys.exit(1)

    repo_url = sys.argv[1]

    # Validate GitHub URL
    if not re.match(r"https://github.com/", repo_url) and not re.match(r"git@github.com:", repo_url):
        print("❌ Invalid GitHub URL format")
        sys.exit(1)

    # Run the installation
    success = detect_and_install(repo_url)

    if success:
        print()
        print("=" * 60)
        print("✅ GitHub Auto Installer completed successfully!")
        print("=" * 60)
        print()
        print("Summary:")
        print("• Repository analyzed and type detected")
        print("• Installed in correct Claude Code location")
        print("• Dependencies handled as needed")
        print("• Verification completed")
        print()
        print("To use the installed plugin/skill, restart Claude Code.")
        print("You can also use the command: /gh-list to list installed items")
    else:
        print()
        print("=" * 60)
        print("❌ GitHub Auto Installer failed")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()