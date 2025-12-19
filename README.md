# Restricted Import System

A Python import restriction system that blocks direct imports of dangerous modules while allowing standard library modules to use them internally.

## The Problem

You want to prevent user code from importing dangerous modules like `os`, `subprocess`, or `sys`. But a naive ban breaks everything—modules like `re`, `tempfile`, and `pathlib` internally depend on these "dangerous" modules.

## The Solution

This system distinguishes between **direct** and **indirect** imports:

- ❌ **Direct import** from user code → Blocked
- ✅ **Indirect import** from stdlib → Allowed

```python
import restricted_imports  # Installs restrictions

# User code CANNOT do these:
import os              # ❌ ImportError
import subprocess      # ❌ ImportError
import sys             # ❌ ImportError

# But these work because stdlib uses forbidden modules internally:
import tempfile        # ✅ Works (tempfile imports os)
import re              # ✅ Works (re imports sys)
from pathlib import Path  # ✅ Works
```

## Quick Start

```python
# IMPORTANT: Import restricted_imports FIRST, before any other imports
import restricted_imports

# Your restricted code here...
import json      # ✅ Works
import hashlib   # ✅ Works
import os        # ❌ ImportError
```

## Import Order Enforcement

The module automatically checks that it's imported **before** any forbidden modules. If you import a forbidden module first, you'll get a clear error:

```python
import subprocess  # ❌ Oops, imported first
import restricted_imports  # RuntimeError!
# "restricted_imports must be imported FIRST!
#  The following forbidden modules were already imported: ['subprocess']"
```

This prevents the common mistake of importing `restricted_imports` too late, after dangerous modules are already loaded.

## Default Forbidden Modules

```
os, subprocess, sys, posix, nt, gc, ctypes, 
shutil, socket, multiprocessing, _thread, threading
```

## Customization

### Custom Forbidden List

```python
from restricted_imports import install

# Only block specific modules
install(forbidden={'os', 'subprocess', 'socket'})
```

### Trust Additional Paths

If you have your own libraries that should be trusted:

```python
from restricted_imports import install

install(extra_trusted_paths=['/path/to/my/trusted/libs'])
```

### Runtime Modifications

```python
from restricted_imports import get_restrictor

restrictor = get_restrictor()

# Add modules to forbidden list
restrictor.add_forbidden('pickle', 'marshal')

# Remove modules from forbidden list
restrictor.remove_forbidden('socket')

# Trust additional paths
restrictor.trust_path('/another/trusted/path')
```

### Temporary Restrictions

Use as a context manager for temporary restrictions:

```python
from restricted_imports import RestrictedImporter

# Restrictions only active inside the block
with RestrictedImporter(forbidden={'os', 'subprocess'}) as r:
    import os  # ❌ ImportError

import os  # ✅ Works (outside context)
```

### Disable Restrictions

```python
from restricted_imports import uninstall

uninstall()  # Removes all restrictions
```

## Bypass Protection

The system hooks both import mechanisms to prevent common bypasses:

```python
import restricted_imports

# All of these are blocked:
import os                           # ❌
__import__('os')                    # ❌
exec("import os")                   # ❌

import importlib
importlib.import_module('os')       # ❌
```

## How It Works

1. **Hooks `builtins.__import__`** — Intercepts all `import` statements
2. **Hooks `importlib.import_module`** — Blocks the importlib bypass
3. **Stack inspection** — Checks the immediate caller of each import
4. **Trusted path detection** — Allows imports from stdlib/site-packages

When an import is attempted:
1. Check if the module is in the forbidden list
2. Walk the call stack to find the immediate caller
3. If caller is in a trusted location (stdlib), allow the import
4. If caller is user code, block the import

## Running Tests

```bash
python test_restricted_imports.py
```

## API Reference

### `install(forbidden=None, extra_trusted_paths=None)`
Install import restrictions. Called automatically on import.

### `uninstall()`
Remove all import restrictions.

### `get_restrictor()`
Get the current `RestrictedImporter` instance.

### `RestrictedImporter` class

| Method | Description |
|--------|-------------|
| `install()` | Activate restrictions |
| `uninstall()` | Deactivate restrictions |
| `add_forbidden(*modules)` | Add modules to forbidden list |
| `remove_forbidden(*modules)` | Remove modules from forbidden list |
| `trust_path(path)` | Add a trusted path |

## Limitations

- **Not a security sandbox**: Determined attackers can find bypasses
- **Python internals**: Can't block access to already-imported modules in `sys.modules`
- **C extensions**: Native code can bypass Python-level restrictions

For true sandboxing, consider OS-level isolation (containers, seccomp, etc.).

## License

MIT
