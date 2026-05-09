import re
from collections.abc import Iterable
from dataclasses import dataclass

from vault.domain.note_type import ID_PREFIX, NoteType

_SLUG_RE = re.compile(r"[^a-z0-9]+")
_DECISION_SUFFIX_RE = re.compile(r"^(\d{4})$")
_PREFIX_TO_TYPE: dict[str, NoteType] = {prefix: nt for nt, prefix in ID_PREFIX.items()}


@dataclass(frozen=True)
class NoteId:
    scope: str
    type: NoteType
    suffix: str

    def __str__(self) -> str:
        return f"{self.scope}-{ID_PREFIX[self.type]}-{self.suffix}"

    @classmethod
    def parse(cls, raw: str) -> "NoteId":
        # Try each prefix from longest to shortest to handle overlap-free matching.
        for prefix in sorted(_PREFIX_TO_TYPE, key=len, reverse=True):
            marker = f"-{prefix}-"
            idx = raw.find(marker)
            if idx <= 0:
                continue
            scope = raw[:idx]
            suffix = raw[idx + len(marker) :]
            if not scope or not suffix:
                continue
            return cls(scope=scope, type=_PREFIX_TO_TYPE[prefix], suffix=suffix)
        raise ValueError(f"unparseable NoteId: {raw!r}")


def slugify(title: str, max_len: int = 60) -> str:
    s = _SLUG_RE.sub("-", title.lower()).strip("-")
    return s[:max_len].rstrip("-")


def next_decision_number(existing_ids: Iterable[str]) -> str:
    highest = 0
    for raw in existing_ids:
        try:
            nid = NoteId.parse(raw)
        except ValueError:
            continue
        if nid.type is not NoteType.DECISION:
            continue
        m = _DECISION_SUFFIX_RE.match(nid.suffix)
        if m:
            highest = max(highest, int(m.group(1)))
    return f"{highest + 1:04d}"
