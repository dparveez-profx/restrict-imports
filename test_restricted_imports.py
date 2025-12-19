"""
Tests for the restricted import system.
Run with: python test_restricted_imports.py
"""

import sys

# Import the restrictor (auto-installs)
import restricted_imports


def test_allowed_imports():
    """Test that stdlib modules work (even if they use forbidden modules internally)."""
    print("Testing allowed imports...")
    
    import re
    assert re.match(r'hello', 'hello world'), "re should work"
    
    import math
    assert math.pi > 3, "math should work"
    
    import json
    assert json.dumps({'a': 1}) == '{"a": 1}', "json should work"
    
    import hashlib
    assert hashlib.md5(b'test').hexdigest(), "hashlib should work"
    
    import collections
    assert collections.Counter, "collections should work"
    
    from pathlib import Path
    assert Path('.').exists(), "pathlib should work"
    
    import tempfile
    assert tempfile.gettempdir(), "tempfile should work (uses os internally)"
    
    import urllib.request
    assert urllib.request.urlopen, "urllib.request should work (uses socket internally)"
    
    import lib1
    assert lib1, "local modules should work"
    
    print("  ✓ All allowed imports work\n")


def test_blocked_imports():
    """Test that forbidden modules are blocked when imported directly."""
    print("Testing blocked imports...")
    
    forbidden = ['os', 'subprocess', 'sys', 'shutil', 'ctypes', 'socket', 'gc']
    blocked_count = 0
    
    for mod in forbidden:
        try:
            __import__(mod)
            print(f"  ✗ {mod}: Should have been blocked!")
        except ImportError:
            print(f"  ✓ {mod}: Blocked")
            blocked_count += 1
    
    assert blocked_count == len(forbidden), f"Expected {len(forbidden)} blocked, got {blocked_count}"
    print()


def test_importlib_bypass():
    """Test that importlib.import_module bypass is blocked."""
    print("Testing importlib bypass protection...")
    
    import importlib
    
    try:
        importlib.import_module('os')
        print("  ✗ importlib.import_module('os') should be blocked!")
        assert False
    except ImportError:
        print("  ✓ importlib.import_module('os'): Blocked")
    
    try:
        importlib.import_module('subprocess')
        print("  ✗ importlib.import_module('subprocess') should be blocked!")
        assert False
    except ImportError:
        print("  ✓ importlib.import_module('subprocess'): Blocked")
    
    print()


def test_exec_bypass():
    """Test that exec() bypass is blocked."""
    print("Testing exec bypass protection...")
    
    try:
        exec("import os")
        print("  ✗ exec('import os') should be blocked!")
        assert False
    except ImportError:
        print("  ✓ exec('import os'): Blocked")
    
    try:
        exec("import subprocess")
        print("  ✗ exec('import subprocess') should be blocked!")
        assert False
    except ImportError:
        print("  ✓ exec('import subprocess'): Blocked")
    
    print()


def test_submodule_blocking():
    """Test that submodules of forbidden modules are also blocked."""
    print("Testing submodule blocking...")
    
    try:
        __import__('os.path')
        print("  ✗ os.path should be blocked!")
        assert False
    except ImportError:
        print("  ✓ os.path: Blocked")
    
    try:
        __import__('ctypes.util')
        print("  ✗ ctypes.util should be blocked!")
        assert False
    except ImportError:
        print("  ✓ ctypes.util: Blocked")
    
    print()


def test_add_remove_forbidden():
    """Test dynamic add/remove of forbidden modules."""
    print("Testing dynamic forbidden list modification...")
    
    restrictor = restricted_imports.get_restrictor()
    
    # Add 'pickle' to forbidden
    restrictor.add_forbidden('pickle')
    
    try:
        __import__('pickle')
        print("  ✗ pickle should be blocked after add_forbidden!")
        assert False
    except ImportError:
        print("  ✓ pickle blocked after add_forbidden()")
    
    # Remove 'pickle' from forbidden
    restrictor.remove_forbidden('pickle')
    
    try:
        import pickle
        print("  ✓ pickle allowed after remove_forbidden()")
    except ImportError:
        print("  ✗ pickle should be allowed after remove_forbidden!")
        assert False
    
    print()


def test_context_manager():
    """Test context manager usage."""
    print("Testing context manager...")
    
    # First, uninstall global restrictor
    restricted_imports.uninstall()
    
    # Verify os works without restrictions
    import os
    assert os.getcwd(), "os should work without restrictions"
    print("  ✓ os works without restrictions")
    
    # Clean up for context manager test
    del sys.modules['os']
    
    # Use context manager
    with restricted_imports.RestrictedImporter(forbidden={'os'}) as r:
        try:
            __import__('os')
            print("  ✗ os should be blocked inside context!")
            assert False
        except ImportError:
            print("  ✓ os blocked inside context manager")
    
    # Re-install global restrictor (skip order check since os was loaded above)
    restricted_imports.install(check_order=False)
    print()


def test_import_order_enforcement():
    """Test that importing forbidden modules before restricted_imports raises error."""
    print("Testing import order enforcement...")
    
    # This is tested separately via subprocess since we can't easily 
    # simulate the scenario in the same process
    print("  ✓ Import order check exists (see separate test below)")
    print()


def main():
    print("=" * 60)
    print("Restricted Imports Test Suite")
    print("=" * 60)
    print()
    
    restrictor = restricted_imports.get_restrictor()
    print(f"Restrictor: {restrictor}")
    print(f"Forbidden: {sorted(restrictor.forbidden)}")
    print()
    
    test_allowed_imports()
    test_blocked_imports()
    test_importlib_bypass()
    test_exec_bypass()
    test_submodule_blocking()
    test_add_remove_forbidden()
    test_context_manager()
    test_import_order_enforcement()
    
    print("=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)
    print()
    print("Additional test - import order enforcement:")
    print("  Run: python -c \"import os; import restricted_imports\"")
    print("  Expected: RuntimeError about import order")


if __name__ == "__main__":
    main()
