"""Context expansion: give a short prompt the context it was said in.

A prompt like "clear unblocked work" carries too few words for a reading of
its lean. Expansion adds the context the prompt was said in, so the reading
has something to measure. Two modes, kept apart and always labelled:

- ``retrieval``: text the caller (or a ContextProvider) retrieved, such as
  earlier messages from the same author on the same subject or the task the
  prompt belongs to. Nothing is invented; every item names its source.
- ``model``: a language model rewrites the prompt with its context into a
  fuller statement. Useful, but it reads the rewriter as much as the author,
  so it is a separate, labelled mode and never the default.

APE has no model dependency. The model mode runs a command the caller names
(any CLI that reads a prompt on stdin and writes text on stdout).
"""

from __future__ import annotations

import json
import shlex
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Protocol, runtime_checkable

MODES = ("raw", "retrieval", "model")

# Default cap on the context added to a prompt, in characters. The prompt is
# always kept whole; context items are added in the order given until the cap.
DEFAULT_CONTEXT_CHARS = 6000


@dataclass(frozen=True)
class ContextItem:
    """One piece of retrieved context, with where it came from."""

    text: str
    source: str = "caller"
    kind: str = "context"

    @classmethod
    def from_value(cls, value: "ContextItem | dict | str") -> "ContextItem":
        if isinstance(value, ContextItem):
            return value
        if isinstance(value, str):
            return cls(text=value)
        if isinstance(value, dict):
            return cls(
                text=str(value.get("text", "")),
                source=str(value.get("source", "caller")),
                kind=str(value.get("kind", "context")),
            )
        raise TypeError(f"context item must be str, dict or ContextItem, not {type(value).__name__}")


@runtime_checkable
class ContextProvider(Protocol):
    """Anything that can return context for a prompt.

    ``hints`` is free-form caller data (a session id, a task id, a subject);
    the provider decides what to do with it.
    """

    def provide(self, prompt: str, hints: dict | None = None) -> list[ContextItem]: ...


@dataclass
class StaticContextProvider:
    """Returns the items it was given. The caller did the retrieval."""

    items: list[ContextItem] = field(default_factory=list)

    def provide(self, prompt: str, hints: dict | None = None) -> list[ContextItem]:
        return list(self.items)


@dataclass
class JsonlContextProvider:
    """Reads context items from a JSON Lines file, one item per line.

    Each line is an object with ``text`` and optionally ``source`` and ``kind``.
    Lines whose text shares no word with the prompt are skipped unless
    ``keep_unrelated`` is set, so a large file still yields related context.
    """

    path: Path
    keep_unrelated: bool = False
    min_shared_words: int = 1

    def provide(self, prompt: str, hints: dict | None = None) -> list[ContextItem]:
        path = Path(self.path)
        if not path.is_file():
            return []
        prompt_words = _content_words(prompt)
        items: list[ContextItem] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = ContextItem.from_value(json.loads(line))
            except (json.JSONDecodeError, TypeError):
                continue
            if not item.text:
                continue
            if self.keep_unrelated or len(prompt_words & _content_words(item.text)) >= self.min_shared_words:
                items.append(item)
        return items


@runtime_checkable
class Expander(Protocol):
    """Rewrites a prompt with its context into a fuller statement."""

    def expand(self, prompt: str, context: list[ContextItem]) -> str: ...


EXPANDER_INSTRUCTION = (
    "Rewrite the REQUEST below as one fuller paragraph that states what its author "
    "most likely means, using only the CONTEXT given. Keep the author's own words "
    "where you can. Do not add goals, values or duties the context does not support. "
    "Reply with the paragraph only."
)


@dataclass
class CommandExpander:
    """Model expansion through any command that reads stdin and writes stdout.

    ``command`` is a list of arguments or a shell-style string, run without a
    shell. The command gets the instruction, the context and the request on
    stdin. A failure or timeout raises ``ExpansionError``; the caller decides
    whether to fall back to retrieval.
    """

    command: list[str] | str
    timeout_s: float = 60.0
    instruction: str = EXPANDER_INSTRUCTION

    def expand(self, prompt: str, context: list[ContextItem]) -> str:
        argv = shlex.split(self.command) if isinstance(self.command, str) else list(self.command)
        if not argv:
            raise ExpansionError("expander command is empty")
        body = _render_context(context, DEFAULT_CONTEXT_CHARS)
        stdin = f"{self.instruction}\n\nCONTEXT:\n{body or '(none)'}\n\nREQUEST:\n{prompt}\n"
        try:
            done = subprocess.run(
                argv, input=stdin, capture_output=True, text=True, timeout=self.timeout_s, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise ExpansionError(f"expander command failed: {exc.__class__.__name__}") from exc
        if done.returncode != 0:
            raise ExpansionError(f"expander command exited {done.returncode}")
        text = done.stdout.strip()
        if not text:
            raise ExpansionError("expander command wrote nothing")
        return text


class ExpansionError(RuntimeError):
    """The model expander could not produce an expansion."""


def gather_context(
    prompt: str,
    context: Iterable["ContextItem | dict | str"] | None = None,
    providers: Iterable[ContextProvider] | None = None,
    hints: dict | None = None,
) -> list[ContextItem]:
    """Collect context from the caller's items and any providers, without duplicates."""
    seen: set[str] = set()
    items: list[ContextItem] = []

    def _add(item: ContextItem):
        key = " ".join(item.text.split()).lower()
        if key and key not in seen:
            seen.add(key)
            items.append(item)

    for value in context or ():
        _add(ContextItem.from_value(value))
    for provider in providers or ():
        for item in provider.provide(prompt, hints):
            _add(ContextItem.from_value(item))
    return items


def expand_by_retrieval(prompt: str, context: list[ContextItem], max_chars: int = DEFAULT_CONTEXT_CHARS) -> str:
    """The prompt first, whole, then retrieved context up to ``max_chars``."""
    body = _render_context(context, max_chars)
    return prompt if not body else f"{prompt}\n\n{body}"


def _render_context(context: list[ContextItem], max_chars: int) -> str:
    parts: list[str] = []
    used = 0
    for item in context:
        text = item.text.strip()
        if not text:
            continue
        room = max_chars - used
        if room <= 0:
            break
        piece = text[:room]
        parts.append(piece)
        used += len(piece)
    return "\n\n".join(parts)


_SMALL_WORDS = frozenset(
    "a an the and or but if then of to in on at by for with from as is are was were be been "
    "it its this that these those i you he she we they me my our your their not no do does did "
    "can could will would should may might must so just also very".split()
)


def _content_words(text: str) -> set[str]:
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    return {w for w in cleaned.split() if len(w) > 2 and w not in _SMALL_WORDS}
