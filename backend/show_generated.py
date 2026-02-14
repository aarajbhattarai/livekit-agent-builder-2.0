#!/usr/bin/env python3
"""
Display generated agent files
"""
from pathlib import Path
import sys

def show_file(file_path: Path):
    """Display file with syntax highlighting"""
    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        return

    print("\n" + "="*70)
    print(f"📄 {file_path.name}")
    print("="*70)

    with open(file_path, 'r') as f:
        content = f.read()
        lines = content.split('\n')

        for i, line in enumerate(lines, 1):
            print(f"{i:4d} │ {line}")

    print(f"\n📊 Size: {file_path.stat().st_size} bytes")
    print(f"📊 Lines: {len(lines)}")


def main():
    workspace = Path(__file__).parent / "test_workspace" / "579613c7-91bc-4af9-9b08-f3b008ccd146"

    if not workspace.exists():
        print("❌ Workspace not found. Run test_pipeline.py first.")
        sys.exit(1)

    print("\n" + "="*70)
    print("🤖 Generated LiveKit Agent Files")
    print("="*70)
    print(f"📁 Workspace: {workspace}")

    files = ["agent.py", "Dockerfile", "pyproject.toml", ".env"]

    for filename in files:
        file_path = workspace / filename
        show_file(file_path)

    print("\n" + "="*70)
    print("✅ All files displayed")
    print("="*70)


if __name__ == "__main__":
    main()
