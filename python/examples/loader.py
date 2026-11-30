"""Loader for the YAML example fixtures in this directory.

A fixture describes a game:
  name, source, notes   text
  nodes                 list of positions
  edges                 list of moves [u, v]
  queries               positions to compute provenance for (default: all)
  expected.values       optional; value and remoteness R of each position

PyYAML is the only third-party dependency of the Python code, and only this
module imports it.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Any

import yaml

# Allow `from provenance import ...` when this file is imported from anywhere.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
from provenance import Graph, Node  # noqa: E402


@dataclass
class Example:
    name: str
    source: str = ''
    graph: Graph = field(default_factory=dict)
    queries: list[Node] = field(default_factory=list)
    expected: dict[str, Any] | None = None
    notes: str = ''


def load_yaml(path: str) -> Example:
    """Load a YAML fixture.  The edges are moves.  To describe an AF, list the
    attack (a, b) as the move (b, a), as in the paper's dual game."""
    with open(path) as f:
        data = yaml.safe_load(f)
    nodes = list(data['nodes'])
    g: Graph = {n: set() for n in nodes}
    for src, dst in data.get('edges') or []:
        g.setdefault(src, set()).add(dst)
        g.setdefault(dst, set())
    return Example(
        name=data['name'],
        source=data.get('source', ''),
        graph=g,
        queries=list(data.get('queries') or list(g.keys())),
        expected=data.get('expected'),
        notes=data.get('notes', ''),
    )


def load_dir(path: str) -> list[Example]:
    """Load every .yaml fixture in a directory, sorted by file name."""
    return [load_yaml(os.path.join(path, fname))
            for fname in sorted(os.listdir(path)) if fname.endswith('.yaml')]
