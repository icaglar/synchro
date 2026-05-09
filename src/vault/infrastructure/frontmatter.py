from dataclasses import dataclass
from typing import Any

import frontmatter
import yaml


class FrontmatterParseError(Exception):
    pass


@dataclass
class ParsedNote:
    metadata: dict[str, Any]
    body: str


def load_note(text: str) -> ParsedNote:
    if not text.lstrip().startswith("---"):
        raise FrontmatterParseError("missing YAML frontmatter delimiter '---'")
    try:
        post = frontmatter.loads(text)
    except yaml.YAMLError as e:
        raise FrontmatterParseError(f"invalid YAML frontmatter: {e}") from e
    if not post.metadata:
        raise FrontmatterParseError("empty or missing frontmatter")
    return ParsedNote(metadata=dict(post.metadata), body=post.content)


def dump_note(metadata: dict[str, Any], body: str) -> str:
    yaml_text = yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True).rstrip()
    normalized = body.lstrip("\n")
    return f"---\n{yaml_text}\n---\n\n{normalized}\n"
