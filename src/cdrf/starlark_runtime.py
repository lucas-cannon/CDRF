"""Restricted Starlark execution, independent of CDRF graph adaptation.

Only caller-supplied values, callbacks and hash-verified modules are visible.
Limits are cooperative safeguards for trusted authors, not process isolation.
The binding exposes cancellation and stack limits, but no heap limit; a single
native operation can allocate memory before the next cancellation checkpoint.
"""
from __future__ import annotations

import hashlib
import ast
import math
import weakref
from dataclasses import dataclass
from functools import lru_cache
from types import MappingProxyType
from typing import Any, Callable, Mapping
from pathlib import Path

import starlark as sl

from .settings import TOO_DEEP, TOO_MUCH_WORK, CheckLimits, Watch

PROFILE = "cdrf-starlark-1/starlark-pyo3-2026.1.3"
_GLOBALS = sl.Globals.extended_by([sl.LibraryExtension.StructType])
_STDLIB = Path(__file__).with_name("stdlib.star").read_bytes()


class StarlarkError(ValueError):
    """An asset, language or evaluation failure, retaining source diagnostics. Going over a limit is `NotFinished` instead."""

    def __init__(self, message: str, kind: str = "evaluation"):
        super().__init__(message)
        self.kind = kind


@dataclass(frozen=True)
class ModuleSource:
    """Exact UTF-8 bytes obtained by the host asset loader, with their SHA-256 pin."""

    source: bytes
    hash: str
    filename: str

    def text(self) -> str:
        actual = "sha256:" + hashlib.sha256(self.source).hexdigest()
        if self.hash != actual:
            raise StarlarkError(f"{self.filename}: module hash mismatch (expected {self.hash}, got {actual})", "asset")
        try:
            return self.source.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise StarlarkError(f"{self.filename}: module must be UTF-8", "asset") from exc


@lru_cache(maxsize=1024)
def _parse(filename: str, source: str):
    try:
        parsed = sl.parse(filename, source, sl.Dialect.standard())
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Constant) and isinstance(node.value, float) and not math.isfinite(node.value):
                raise StarlarkError(f"{filename}:{node.lineno}: nonfinite numeric literal", "math")
        return parsed
    except sl.StarlarkError as exc:
        raise StarlarkError(str(exc), "syntax") from exc


@lru_cache(maxsize=1024)
def _compile(filename: str, source: str):
    # The binding serializes nonfinite floats as null. Validate inside
    # Starlark before crossing that boundary, including nested values.
    # Definitions retain their original source lines; the final result
    # expression gains a preceding load line.
    _parse(filename, source)
    host_ast = ast.parse(source)
    final_load = (host_ast.body and isinstance(host_ast.body[-1], ast.Expr)
                  and isinstance(host_ast.body[-1].value, ast.Call)
                  and isinstance(host_ast.body[-1].value.func, ast.Name)
                  and host_ast.body[-1].value.func.id == "load")
    if host_ast.body and isinstance(host_ast.body[-1], ast.Expr) and not final_load:
        last = host_ast.body[-1]
        lines = source.splitlines(keepends=True)
        offset = sum(len(line) for line in lines[:last.lineno - 1]) + last.col_offset
        expression = source[offset:]
        source = source[:offset] + 'load("cdrf", _cdrf_checked="checked")\n_cdrf_checked(' + expression + '\n)'
    return _parse(filename, source)


def _sum(values):
    value = sum(values)
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("result is not a finite number")
    return value


def _clamp(value, low, high):
    if low > high:
        raise ValueError("clamp lower bound exceeds upper bound")
    return min(max(value, low), high)


_MATH = {name: getattr(math, name) for name in (
    "sin", "cos", "tan", "asin", "acos", "atan", "atan2", "sqrt", "floor", "ceil", "exp", "log",
)}
_MATH.update(pow=math.pow, clamp=_clamp, sum=_sum)


class Execution:
    """Runs of Starlark, one after another: the modules loaded for them, and the present one's count of the work limit.

    Nested lazy callbacks may evaluate against new modules in this execution.
    A callback must never read or re-enter the mutable Starlark module currently
    being evaluated. What is kept from run to run is the declared modules, frozen and
    loaded with nothing of a robot in reach. Each run has variables and callbacks of its own.

    - `watch`: what the run is part of, whose clock it is under. Without one, each `evaluate` is work of its own,
      within `limits`.
    """

    def __init__(self, modules: Mapping[str, ModuleSource] | None = None, limits: CheckLimits | None = None,
                 watch: Watch | None = None):
        self.watch = watch or Watch(limits or CheckLimits())
        self.limits = self.watch.limits
        sources = {"cdrf": ModuleSource(_STDLIB, "sha256:" + hashlib.sha256(_STDLIB).hexdigest(), "cdrf/stdlib.star")}
        sources.update(modules or {})
        self.modules = MappingProxyType(sources)
        if len(self.modules) > self.limits.modules:
            self.watch.stop("too many Starlark modules")
        self.steps = 0
        self._loaded = {}
        self._loading = []
        self._loader_error = None
        self._callback_error = None
        # These two refer back to this execution weakly. Python's garbage collector
        # can't see through the binding's objects, so a loop through one would keep
        # the execution and its modules for good.
        this = weakref.ref(self)
        self.options = sl.EvalOptions(check_cancelled=lambda: this()._check(), max_callstack_size=self.limits.call_depth)
        self.loader = sl.FileLoader(lambda name: this()._load_boundary(name))

    def start(self, watch: Watch) -> None:
        """Begin another run, as part of `watch`, as if in a new execution but for the modules loaded so far. What loading
        depends on, all limits but the time, must be as it was."""
        self.watch, self.limits, self.steps = watch, watch.limits, 0
        self._loader_error = self._callback_error = None  # of a run that a limit stopped

    def _load_boundary(self, name):
        # FileLoader serializes Python exceptions into Starlark diagnostics.
        # Keep the typed cause separately, rather than parsing its error text.
        try:
            return self._load(name)
        except StarlarkError as exc:
            self._loader_error = exc
            raise

    def _error(self, exc):
        cause = self._loader_error or self._callback_error
        self._loader_error = self._callback_error = None
        return StarlarkError(str(exc), cause.kind if cause else "evaluation")

    def _callback(self, callback):
        def invoke(*args, **kwargs):
            try:
                return callback(*args, **kwargs)
            except ValueError as exc:
                if hasattr(exc, "kind"):
                    self._callback_error = StarlarkError(str(exc), exc.kind)
                raise
        return invoke

    def _check(self):
        self.steps += 1
        if self.steps > self.limits.steps_per_run:
            self.watch.stop(TOO_MUCH_WORK)
        self.watch.check()
        return False

    def _size(self, source: bytes, filename: str):
        if len(source) > self.limits.module_bytes:
            self.watch.stop(f"{filename} is too large")

    def _load(self, name):
        self._check()
        if name in self._loading:
            raise StarlarkError("module import cycle: " + " -> ".join([*self._loading, name]), "dependency")
        if name in self._loaded:
            return self._loaded[name]
        if name not in self.modules:
            raise StarlarkError(f"undeclared Starlark module {name!r}", "asset")
        entry = self.modules[name]
        self._size(entry.source, entry.filename)
        source = entry.text()
        self._loading.append(name)
        # Its steps are its own, not those of the run that happens to be the first to need it.
        before, self.steps = self.steps, 0
        self.watch.tell(("load", "", name, ""))
        try:
            _, module = self._evaluate(source, entry.filename, {}, {})
            frozen = module.freeze()
            self._loaded[name] = frozen
            return frozen
        finally:
            self.watch.tell()
            self.steps = before
            self._loading.pop()

    def _evaluate(self, source, filename, bindings, callbacks):
        if self.watch.steps:
            return self._run(source, filename, bindings, callbacks)
        self.steps = 0
        self.watch.enter(("run", "", filename, ""))
        try:
            return self._run(source, filename, bindings, callbacks)
        finally:
            self.watch.leave()

    def _run(self, source, filename, bindings, callbacks):
        self._check()
        self._size(source.encode("utf-8"), "the Starlark source")
        module = sl.Module()
        module["pi"] = math.pi
        for name, callback in _MATH.items():
            module.add_callable(name, callback)
        for name, value in bindings.items():
            module[name] = value
        for name, callback in callbacks.items():
            module.add_callable(name, self._callback(callback))
        try:
            parsed = _compile(filename, source)
            self.watch.tell(("starlark", "", filename, ""))
            try:
                value = sl.eval_with(self.options, module, parsed, _GLOBALS, self.loader).value
            finally:
                self.watch.tell()
            self._check()
            return value, module
        except sl.StarlarkError as exc:
            self.watch.still()  # a limit: the library passes on only the text of what its callbacks raise
            if "\nerror: Starlark call stack overflow\n" in str(exc):
                self.watch.stop(TOO_DEEP)
            raise self._error(exc) from exc

    def evaluate(self, source: str, bindings: Mapping[str, Any] | None = None,
                 callbacks: Mapping[str, Callable] | None = None, filename: str = "<expression>"):
        """Evaluate source with explicit capabilities; results must cross the JSON value boundary."""
        return self._evaluate(source, filename, bindings or {}, callbacks or {})[0]

    def call(self, module: str, function: str, *args, **kwargs):
        """Call an exported function in a declared, verified module."""
        return self.evaluate(f'load({module!r}, _cdrf_called={function!r})\n_cdrf_called(*_cdrf_args, **_cdrf_kwargs)',
                             {"_cdrf_args": list(args), "_cdrf_kwargs": kwargs})
