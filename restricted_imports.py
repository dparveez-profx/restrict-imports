"""
Restricted Import System
========================
Blocks direct imports of dangerous modules while allowing standard library
modules to import them internally (e.g., `re` can import `sys`).
"""

import builtins
import sys
import sysconfig
from pathlib import Path
import importlib

# Track our own method names to skip them in stack traces
_INTERNAL_METHODS = frozenset({
    '_restricted_import',
    '_restricted_importlib_import', 
    '_should_block_import',
    '_get_first_untrusted_caller',
    '_is_forbidden',
    '_is_path_trusted',
})


class RestrictedImporter:
    """
    A sophisticated import restriction system that distinguishes between
    direct user imports and indirect imports from trusted modules.
    
    The key insight: check who is DIRECTLY calling the import. If it's
    standard library code, allow it. If it's user code, block it.
    """
    
    DEFAULT_FORBIDDEN = frozenset({
        'os', 'subprocess', 'sys', 'posix', 'nt', 
        'gc', 'ctypes', 'shutil', 'socket', 'multiprocessing',
        '_thread', 'threading',
    })
    
    def __init__(self, forbidden=None, extra_trusted_paths=None):
        """
        Args:
            forbidden: Set of module names to block (uses default if None)
            extra_trusted_paths: Additional paths to trust (e.g., your own libs)
        """
        self.forbidden = set(forbidden if forbidden is not None else self.DEFAULT_FORBIDDEN)
        self._original_import = builtins.__import__
        self._original_importlib_import = importlib.import_module
        self._checking = False
        self._trusted_paths = self._build_trusted_paths(extra_trusted_paths or [])
    
    def _build_trusted_paths(self, extra_paths):
        """Build set of trusted paths (stdlib, site-packages, etc.)"""
        trusted = set()
        
        stdlib = sysconfig.get_path('stdlib')
        if stdlib:
            trusted.add(Path(stdlib).resolve())
        
        for name in ['purelib', 'platlib']:
            path = sysconfig.get_path(name)
            if path:
                trusted.add(Path(path).resolve())
        
        for path in sys.path:
            if path:
                try:
                    p = Path(path).resolve()
                    path_str = str(p)
                    if any(x in path_str for x in ['site-packages', 'dist-packages', 'lib/python', 'lib64/python']):
                        trusted.add(p)
                except (OSError, ValueError):
                    pass
        
        for p in extra_paths:
            trusted.add(Path(p).resolve())
        
        return trusted
    
    def _is_path_trusted(self, filepath):
        """Check if a file path is in a trusted location."""
        try:
            caller_path = Path(filepath).resolve()
            for trusted in self._trusted_paths:
                try:
                    caller_path.relative_to(trusted)
                    return True
                except ValueError:
                    continue
        except (OSError, ValueError):
            pass
        return False
    
    def _get_first_untrusted_caller(self):
        """
        Walk up the call stack and find the first real caller.
        Returns tuple (filename, is_untrusted).
        """
        try:
            frame = sys._getframe(1)
        except (AttributeError, ValueError):
            return None, True
        
        while frame:
            filename = frame.f_code.co_filename
            func_name = frame.f_code.co_name
            
            if not filename:
                frame = frame.f_back
                continue
            
            if func_name in _INTERNAL_METHODS:
                frame = frame.f_back
                continue
            
            if 'importlib' in filename:
                frame = frame.f_back
                continue
            
            if filename.startswith('<'):
                return filename, True
            
            return filename, not self._is_path_trusted(filename)
        
        return None, False
    
    def _should_block_import(self):
        """Determine if the current import should be blocked."""
        if self._checking:
            return False
        
        self._checking = True
        try:
            _, is_untrusted = self._get_first_untrusted_caller()
            return is_untrusted
        finally:
            self._checking = False
    
    def _is_forbidden(self, name):
        """Check if a module name is forbidden."""
        root_module = name.split('.')[0]
        return name in self.forbidden or root_module in self.forbidden
    
    def _restricted_import(self, name, globals=None, locals=None, fromlist=(), level=0):
        """Replacement for builtins.__import__ that enforces restrictions."""
        if self._is_forbidden(name) and self._should_block_import():
            raise ImportError(
                f"Import of '{name}' is restricted. "
                f"This module is not available in the restricted environment."
            )
        return self._original_import(name, globals, locals, fromlist, level)
    
    def _restricted_importlib_import(self, name, package=None):
        """Replacement for importlib.import_module that enforces restrictions."""
        if self._is_forbidden(name) and self._should_block_import():
            raise ImportError(
                f"Import of '{name}' is restricted. "
                f"This module is not available in the restricted environment."
            )
        return self._original_importlib_import(name, package)
    
    def install(self):
        """Install the import restrictions."""
        builtins.__import__ = self._restricted_import
        importlib.import_module = self._restricted_importlib_import
        return self
    
    def uninstall(self):
        """Remove the import restrictions."""
        builtins.__import__ = self._original_import
        importlib.import_module = self._original_importlib_import
    
    def add_forbidden(self, *modules):
        """Add modules to the forbidden list."""
        self.forbidden.update(modules)
        return self
    
    def remove_forbidden(self, *modules):
        """Remove modules from the forbidden list."""
        self.forbidden -= set(modules)
        return self
    
    def trust_path(self, path):
        """Add a path to the trusted paths list."""
        self._trusted_paths.add(Path(path).resolve())
        return self
    
    def __enter__(self):
        self.install()
        return self
    
    def __exit__(self, *args):
        self.uninstall()
    
    def __repr__(self):
        return f"RestrictedImporter(forbidden={self.forbidden})"


# =============================================================================
# Import Order Enforcement
# =============================================================================

# Modules that Python loads during startup (before any user code runs)
# These are expected to be in sys.modules and don't indicate user imports
_PYTHON_STARTUP_MODULES = frozenset({
    'sys', 'builtins', 'posix', 'nt', '_thread', 'threading',
    'os', 'os.path',  # Loaded by site.py
})


def _check_import_order(forbidden):
    """
    Ensure restricted_imports is imported FIRST, before any forbidden modules.
    Raises RuntimeError if forbidden modules were imported by user code.
    
    Excludes modules that Python loads during startup automatically.
    """
    # Only check modules that wouldn't be loaded by Python startup
    user_forbidden = set(forbidden) - _PYTHON_STARTUP_MODULES
    
    already_loaded = []
    for mod in user_forbidden:
        if mod in sys.modules:
            already_loaded.append(mod)
    
    if already_loaded:
        raise RuntimeError(
            f"restricted_imports must be imported FIRST!\n"
            f"The following forbidden modules were already imported: {already_loaded}\n"
            f"Move 'import restricted_imports' to the top of your entry point."
        )


# =============================================================================
# Module-level API
# =============================================================================

_restrictor = None


def install(forbidden=None, extra_trusted_paths=None, check_order=True):
    """
    Install import restrictions.
    
    Args:
        forbidden: Set of module names to block (uses defaults if None)
        extra_trusted_paths: Paths to treat as trusted
        check_order: If True, raises error if forbidden modules already imported
    
    Returns:
        The RestrictedImporter instance
    """
    global _restrictor
    
    effective_forbidden = forbidden if forbidden is not None else RestrictedImporter.DEFAULT_FORBIDDEN
    
    if check_order:
        _check_import_order(effective_forbidden)
    
    _restrictor = RestrictedImporter(
        forbidden=forbidden, 
        extra_trusted_paths=extra_trusted_paths
    )
    _restrictor.install()
    return _restrictor


def uninstall():
    """Remove import restrictions."""
    global _restrictor
    if _restrictor:
        _restrictor.uninstall()
        _restrictor = None


def get_restrictor():
    """Get the current restrictor instance."""
    return _restrictor


# Auto-install when imported
install()
