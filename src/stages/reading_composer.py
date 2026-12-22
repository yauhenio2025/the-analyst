"""Prompts for the reading shape (study 2026-12-22): a plain draft, a second reader with the engine's moves, a check that
only rules, a revision, and a list of the finished reading's findings. All wording comes from records: the engine's
`process.reading` and the shared blocks in src/operationalizations/reading_blocks.yaml. This module only puts them together.
"""
from __future__ import annotations

import difflib
import re
from functools import lru_cache
from pathlib import Path

import yaml

from src.operationalizations.schemas import ReadingSpec
from src.stages.process_composer import LEDGER_HEADING, ProcessPrompt

BLOCKS_PATH = Path(__file__).resolve().parents[1] / "operationalizations" / "reading_blocks.yaml"
CRITIC = "You are a demanding scholarly critic. You check claims about texts against the texts."
RULE = "\n\n=====\n\n"


@lru_cache(maxsize=1)
def blocks() -> dict[str, str]:
    return yaml.safe_load(BLOCKS_PATH.read_text(encoding="utf-8"))


def source_text(documents: dict[str, str]) -> str:
    return "\n\n".join(f'<document key="{k}">\n{t}\n</document>' for k, t in documents.items())


def shared_passages(documents: dict[str, str], limit: int = 40) -> str:
    """Passages the works share, found by code: sentence pairs that were changed, and sentences one work has between two shared ones."""
    words = lambda t: re.findall(r"[^\W\d_]+", t.lower())
    docs = {k: [x for x in (re.sub(r"\s+", " ", y).strip() for y in re.split(r"(?<=[.!?])\s+|\n\s*\n", t)) if len(words(x)) >= 8] for k, t in documents.items()}
    keys, changed, gaps, same = list(docs), [], [], 0
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            wb = [words(x) for x in docs[b]]
            index: dict[tuple, set[int]] = {}
            for j, w in enumerate(wb):
                for g in zip(w, w[1:], w[2:], w[3:]):
                    index.setdefault(g, set()).add(j)
            match = []
            for x in docs[a]:
                w, hits = words(x), {}
                for g in zip(w, w[1:], w[2:], w[3:]):
                    for j in index.get(g, ()):
                        hits[j] = hits.get(j, 0) + 1
                best = max(((difflib.SequenceMatcher(None, w, wb[j], autojunk=False).ratio(), j) for j in sorted(hits, key=hits.get, reverse=True)[:3]), default=(0, -1))
                match.append(best if best[0] >= 0.6 else (0, -1))
            for n, (ratio, j) in enumerate(match):
                if ratio:
                    out = " ".join(sorted(set(words(docs[a][n])) - set(wb[j])))
                    new = " ".join(sorted(set(wb[j]) - set(words(docs[a][n]))))
                    if not (out or new) or difflib.SequenceMatcher(None, out.replace(" ", ""), new.replace(" ", "")).ratio() > 0.8:
                        same += 1   # identical, or a scanning error
                    else:
                        changed.append((ratio, a, docs[a][n], b, docs[b][j]))
                elif 0 < n < len(match) - 1 and match[n - 1][0] and match[n + 1][0]:
                    gaps.append((a, docs[a][n], b))
            back = {j for r, j in match if r}
            gaps += [(b, docs[b][j], a) for j in range(1, len(wb) - 1) if j not in back and j - 1 in back and j + 1 in back]
    if not (changed or gaps):
        return ""
    rows = [f'- CHANGED\n  {a}: "{x}"\n  {b}: "{y}"' for _, a, x, b, y in sorted(changed)[:limit]]
    rows += [f'- ONLY IN {a}, between passages it shares with {b}: "{x}"' for a, x, b in gaps[:limit]]
    return (f"Passages these works share, lined up by code ({same} further sentences are the same in two works). "
            "Scanning errors may cause some differences.\n" + "\n".join(rows))


def _task(spec: ReadingSpec, several: bool) -> str:
    return spec.task.format(what="works by one author" if several else "text", dev=", and how it develops across the works" if several else "")


def _writing(spec: ReadingSpec, several: bool) -> str:
    return blocks()["writing"].format(words=spec.words_several if several else spec.words_one)


def _pair(draft: str, findings: str) -> str:
    return f"DRAFT READING\n\n{draft}{RULE}SEPARATE FINDINGS\n\n{findings}"


def _prompt(engine_key: str, step: str, kind: str, system: str, documents: dict[str, str], ask: str, context: str = "") -> ProcessPrompt:
    lead = f"{context}{RULE}" if context else ""
    return ProcessPrompt(engine_key=engine_key, step_key=step, kind=kind, system=system, user=f"{lead}{source_text(documents)}\n\n{ask}",
                         model_tier="strong", label=f"{engine_key} | {step}")


def draft_prompt(engine_key: str, spec: ReadingSpec, documents: dict[str, str], context: str = "") -> ProcessPrompt:
    several = len(documents) > 1
    return _prompt(engine_key, "draft", "synthesize", _task(spec, several), documents, _writing(spec, several), context)


def second_reader_prompt(engine_key: str, spec: ReadingSpec, documents: dict[str, str], context: str = "") -> ProcessPrompt:
    several, b = len(documents) > 1, blocks()
    if not spec.moves:
        ask = f"Read the whole source closely and return what is most worth saying about it. Keep at most 14 findings, the best you have.\n\n{b['finding']}\n\n{b['cards']}"
        return _prompt(engine_key, "second_reader", "extract", _task(spec, several), documents, ask, context)
    moves = "\n".join(f"- **{m.key.replace('_', ' ')}**: {m.do} Beware of {m.beware}." for m in spec.moves + (spec.corpus_moves if several else []))
    aligned = shared_passages(documents) if several else ""
    ask = ("Work through every move below on the whole source, one at a time. Look especially for passages far apart that bear on each other. "
           "Many moves will find nothing worth keeping: pass over those in silence. Keep at most 14 findings, the best you have."
           f"\n\n{moves}\n\n{aligned}\n\n{b['finding']}\n\n{b['cards']}")
    return _prompt(engine_key, "second_reader", "extract", f"{_task(spec, several)}\n\n{spec.question}", documents, ask, context)


def check_prompt(engine_key: str, documents: dict[str, str], draft: str, findings: str) -> ProcessPrompt:
    return _prompt(engine_key, "check", "verify", CRITIC, documents, f"{blocks()['check']}\n\n{_pair(draft, findings)}")


def revise_prompt(engine_key: str, spec: ReadingSpec, documents: dict[str, str], draft: str, findings: str, ruled: str, context: str = "") -> ProcessPrompt:
    several = len(documents) > 1
    ask = f"{blocks()['revise']}\n\n{_writing(spec, several)}{RULE}{_pair(draft, findings)}{RULE}CHECK\n\n{ruled}"
    return _prompt(engine_key, "revise", "synthesize", _task(spec, several), documents, ask, context)


def findings_list_prompt(engine_key: str, documents: dict[str, str], reading: str) -> ProcessPrompt:
    several = len(documents) > 1
    doc = " — doc: <document key>" if several else ""
    shape = (f'{LEDGER_HEADING}\n- [F1] <finding in one sentence> — dim: finding — anchor: "<verbatim>"{doc}'
             f' — anchor-b: "<second passage, if there is one>"{" — doc-b: <document key>" if several else ""} — confidence: high|medium|low')
    return _prompt(engine_key, "findings_list", "extract", CRITIC, documents, f"{blocks()['findings_list']}\n\nOutput exactly this and nothing else:\n{shape}{RULE}READING\n\n{reading}")
