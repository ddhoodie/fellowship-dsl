import argparse
import os
import re
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from lsprotocol.types import (
    TEXT_DOCUMENT_COMPLETION,
    CompletionItem,
    CompletionItemKind,
    CompletionList,
    CompletionOptions,
    CompletionParams,
)
from textx_ls_server.server import TextXLanguageServer

_BLOCK_KEYWORDS: Dict[Optional[str], Tuple[str, ...]] = {
    None: ("trip", "place", "person"),
    "trip": ("description", "currency", "import", "place", "person"),
    "place": ("description", "requires_visa", "stays", "transports"),
    "stays": ("stay",),
    "stay": (
        "quality",
        "fits",
        "price_per_night",
        "price_per_night_per_person",
        "link",
        "area",
        "description",
    ),
    "transports": ("flight", "bus", "car"),
    "flight": ("way", "departs", "returns", "price_per_person"),
    "bus": ("way", "departs", "returns", "price_per_person"),
    "car": ("seats", "price", "price_per_person", "count"),
    "person": ("knows", "partner", "visas", "free", "wants", "refuses"),
    "wants": (
        "transport",
        "with partner",
        "only_if",
        "without",
        "days",
        "dates",
        "seasons",
        "quality",
        "people",
        "budget",
    ),
    "refuse_entry": ("seasons", "transport", "dates", "if_going"),
    "free": ("except",),
    "dates": ("except",),
    "except": ("keep",),
}

_TRANSPORTS = ("car", "bus", "flight")
_SEASONS = ("spring", "summer", "autumn", "winter")
_QUALITIES = ("low", "medium", "high")
_WAYS = ("return", "oneway")
_WEEK_PARTS = ("weekends", "workdays")

_COMMENT_RE = re.compile(r"//[^\n]*|/\*[\s\S]*?\*/")
_PERSON_DECL_RE = re.compile(r"\bperson\s+([A-Za-z_]\w*)\b")
_PLACE_DECL_RE = re.compile(r"\bplace\s+([A-Za-z_]\w*)\b")
_IMPORT_RE = re.compile(r'\bimport\s+"([^"]+)"')
_REQUIRES_VISA_RE = re.compile(r"\brequires_visa\s+([A-Za-z_]\w*)\b")
_VISAS_LIST_RE = re.compile(r"\bvisas\s*\[([^\]]*)\]")


def _strip_comments(text: str) -> str:
    def _replace(match: re.Match) -> str:
        return "".join("\n" if ch == "\n" else " " for ch in match.group(0))

    return _COMMENT_RE.sub(_replace, text)


def _offset_at(text: str, line: int, character: int) -> int:
    lines = text.splitlines(keepends=True)
    if line < 0:
        return 0
    if line >= len(lines):
        return len(text)
    return sum(len(lines[i]) for i in range(line)) + min(character, len(lines[line]))


def _extract_symbols_from_text(
    text: str, persons: Set[str], places: Set[str], visas: Set[str]
) -> List[str]:
    clean = _strip_comments(text)
    persons.update(_PERSON_DECL_RE.findall(clean))
    places.update(_PLACE_DECL_RE.findall(clean))
    visas.update(_REQUIRES_VISA_RE.findall(clean))
    for block in _VISAS_LIST_RE.findall(clean):
        visas.update(re.findall(r"[A-Za-z_]\w*", block))
    return _IMPORT_RE.findall(clean)


def collect_symbols(
    source: str,
    file_path: Optional[str] = None,
    workspace_sources: Optional[Dict[str, str]] = None,
) -> Dict[str, List[str]]:
    """Collect person, place, and visa names from the document, imports, and siblings."""
    persons: Set[str] = set()
    places: Set[str] = set()
    visas: Set[str] = set()
    visited: Set[str] = set()

    norm_ws: Dict[str, str] = {}
    if workspace_sources:
        for path, text in workspace_sources.items():
            if path:
                norm_ws[os.path.abspath(path)] = text

    def _read_path(path: str) -> Optional[str]:
        abs_path = os.path.abspath(path)
        if abs_path in norm_ws:
            return norm_ws[abs_path]
        try:
            with open(abs_path, encoding="utf-8") as handle:
                return handle.read()
        except OSError:
            return None

    def _visit(text: str, current_path: Optional[str]) -> None:
        imports = _extract_symbols_from_text(text, persons, places, visas)
        if not current_path:
            return
        base_dir = os.path.dirname(os.path.abspath(current_path))
        for rel_uri in imports:
            target = os.path.abspath(os.path.join(base_dir, rel_uri))
            if target in visited:
                continue
            visited.add(target)
            content = _read_path(target)
            if content is not None:
                _visit(content, target)

    if file_path:
        abs_current = os.path.abspath(file_path)
        visited.add(abs_current)
    _visit(source, file_path)

    # Also scan open workspace .fellas files and sibling .fellas files in the same folder
    # so editing e.g. people.fellas still completes places defined in budva.fellas.
    for path, text in norm_ws.items():
        if path.endswith(".fellas") and path not in visited:
            visited.add(path)
            _visit(text, path)

    if file_path:
        base_dir = os.path.dirname(os.path.abspath(file_path))
        try:
            for entry in sorted(os.listdir(base_dir)):
                if not entry.endswith(".fellas"):
                    continue
                target = os.path.abspath(os.path.join(base_dir, entry))
                if target in visited:
                    continue
                visited.add(target)
                content = _read_path(target)
                if content is not None:
                    _visit(content, target)
        except OSError:
            pass

    return {
        "persons": sorted(persons),
        "places": sorted(places),
        "visas": sorted(visas),
    }


def _classify_block(header: str, parent: Optional[str]) -> str:
    stripped = header.strip()
    if parent == "refuses":
        return "refuse_entry"
    match = re.match(r"([A-Za-z_]\w*)\b", stripped)
    if not match:
        return "unknown"
    keyword = match.group(1)
    if keyword in (
        "trip",
        "place",
        "stays",
        "stay",
        "transports",
        "flight",
        "bus",
        "car",
        "person",
        "free",
        "wants",
        "dates",
        "refuses",
        "except",
    ):
        return keyword
    return "unknown"


def _enclosing_blocks(prefix: str) -> List[str]:
    stack: List[str] = []
    in_string: Optional[str] = None
    header_start = 0
    i = 0
    length = len(prefix)
    while i < length:
        ch = prefix[i]
        if in_string is not None:
            if ch == "\\" and i + 1 < length:
                i += 2
                continue
            if ch == in_string:
                in_string = None
            i += 1
            continue
        if ch in ('"', "'"):
            in_string = ch
        elif ch == "{":
            header = prefix[header_start:i]
            # Use only the last non-empty line of the header before '{'
            header_lines = [ln.strip() for ln in header.splitlines() if ln.strip()]
            header_text = header_lines[-1] if header_lines else ""
            parent = stack[-1] if stack else None
            stack.append(_classify_block(header_text, parent))
            header_start = i + 1
        elif ch == "}":
            if stack:
                stack.pop()
            header_start = i + 1
        i += 1
    return stack


def _unclosed_bracket_stmt(before_word: str) -> Optional[str]:
    depth = 0
    in_string: Optional[str] = None
    for idx in range(len(before_word) - 1, -1, -1):
        ch = before_word[idx]
        if ch in ('"', "'"):
            if in_string is None:
                in_string = ch
            elif in_string == ch:
                in_string = None
            continue
        if in_string is not None:
            continue
        if ch == "]":
            depth += 1
        elif ch == "[":
            if depth == 0:
                # Grab the keyword before '[' on the same line
                line_start = before_word.rfind("\n", 0, idx) + 1
                brace_start = max(
                    before_word.rfind("{", 0, idx),
                    before_word.rfind("}", 0, idx),
                )
                start = max(line_start, brace_start + 1)
                return before_word[start:]
            depth -= 1
        elif ch in ("{", "}"):
            return None
    return None


def _current_line_stmt(before_word: str) -> str:
    line_start = before_word.rfind("\n") + 1
    brace_start = max(before_word.rfind("{"), before_word.rfind("}"))
    return before_word[max(line_start, brace_start + 1) :]


def _make_items(
    labels: Sequence[str],
    partial: str,
    kind: CompletionItemKind,
    detail: Optional[str] = None,
) -> List[CompletionItem]:
    low = partial.lower()
    items: List[CompletionItem] = []
    for label in labels:
        if low and not label.lower().startswith(low):
            continue
        items.append(CompletionItem(label=label, kind=kind, detail=detail))
    return items


def _only_if_completions(
    expr_before_word: str,
    partial: str,
    persons: Sequence[str],
) -> List[CompletionItem]:
    tokens = re.findall(r"\(|\)|\b[A-Za-z_]\w*\b", expr_before_word)
    if not tokens or tokens[-1] in ("(", "and", "or"):
        return _make_items(persons, partial, CompletionItemKind.Reference, "person")
    return _make_items(("and", "or"), partial, CompletionItemKind.Operator, "operator")


def get_completions(
    source: str,
    line: int,
    character: int,
    file_path: Optional[str] = None,
    workspace_sources: Optional[Dict[str, str]] = None,
) -> List[CompletionItem]:
    """Compute context-aware LSP completion items for a Fellowship document."""
    clean = _strip_comments(source)
    offset = _offset_at(clean, line, character)
    prefix = clean[:offset]

    word_match = re.search(r"([A-Za-z_]\w*)$", prefix)
    if word_match:
        partial = word_match.group(1)
        before_word = prefix[: word_match.start()]
    else:
        partial = ""
        before_word = prefix

    blocks = _enclosing_blocks(before_word)
    current_block = blocks[-1] if blocks else None
    symbols = collect_symbols(source, file_path, workspace_sources)

    bracket_stmt = _unclosed_bracket_stmt(before_word)
    stmt = bracket_stmt if bracket_stmt is not None else _current_line_stmt(before_word)
    stripped = stmt.strip()

    # 1. Directly inside refuses { ... }: expect a place name
    if current_block == "refuses" and not stripped:
        return _make_items(
            symbols["places"], partial, CompletionItemKind.Module, "place"
        )

    # 2. List contexts ([ ... ])
    if bracket_stmt is not None:
        list_head = re.match(r"([A-Za-z_]\w*)\s*\[", stripped)
        if list_head:
            kw = list_head.group(1)
            if kw in ("knows", "without", "if_going"):
                return _make_items(
                    symbols["persons"], partial, CompletionItemKind.Reference, "person"
                )
            if kw == "transport":
                return _make_items(
                    _TRANSPORTS, partial, CompletionItemKind.EnumMember, "transport"
                )
            if kw == "seasons":
                return _make_items(
                    _SEASONS, partial, CompletionItemKind.EnumMember, "season"
                )
            if kw == "quality":
                return _make_items(
                    _QUALITIES, partial, CompletionItemKind.EnumMember, "quality"
                )
            if kw == "visas":
                return _make_items(
                    symbols["visas"], partial, CompletionItemKind.Value, "visa"
                )
            if kw in ("free", "except", "keep", "dates"):
                return _make_items(
                    _WEEK_PARTS, partial, CompletionItemKind.EnumMember, "period"
                )
        return []

    # 3. Single-line / non-bracketed field value contexts
    if re.match(r"^wants\s+$", stmt.lstrip()):
        return _make_items(
            symbols["places"], partial, CompletionItemKind.Module, "place"
        )

    if re.match(r"^(partner|without|if_going)\s+$", stmt.lstrip()):
        return _make_items(
            symbols["persons"], partial, CompletionItemKind.Reference, "person"
        )

    only_if_match = re.match(r"^only_if\s+(.*)$", stmt.lstrip())
    if only_if_match:
        return _only_if_completions(only_if_match.group(1), partial, symbols["persons"])

    if re.match(r"^transport\s+$", stmt.lstrip()):
        return _make_items(
            _TRANSPORTS, partial, CompletionItemKind.EnumMember, "transport"
        )

    if re.match(r"^seasons\s+$", stmt.lstrip()):
        return _make_items(
            _SEASONS, partial, CompletionItemKind.EnumMember, "season"
        )

    if re.match(r"^quality\s+$", stmt.lstrip()):
        return _make_items(
            _QUALITIES, partial, CompletionItemKind.EnumMember, "quality"
        )

    if re.match(r"^way\s+$", stmt.lstrip()):
        return _make_items(_WAYS, partial, CompletionItemKind.EnumMember, "way")

    if re.match(r"^with\s+$", stmt.lstrip()):
        return _make_items(("partner",), partial, CompletionItemKind.Keyword, "keyword")

    if re.match(r"^requires_visa\s+$", stmt.lstrip()):
        return _make_items(symbols["visas"], partial, CompletionItemKind.Value, "visa")

    if re.match(r"^(free|except|keep|dates)\s+$", stmt.lstrip()):
        return _make_items(
            _WEEK_PARTS, partial, CompletionItemKind.EnumMember, "period"
        )

    # 4. Block-level keyword completion at start of a statement
    if not stripped:
        keywords = _BLOCK_KEYWORDS.get(current_block, ())
        return _make_items(keywords, partial, CompletionItemKind.Keyword, "keyword")

    return []


class FellowshipLanguageServer(TextXLanguageServer):
    """textX-LS language server extended with Fellowship completion."""

    def __init__(self) -> None:
        super().__init__()
        self._register_fellowship_features()

    def _register_fellowship_features(self) -> None:
        @self.feature(
            TEXT_DOCUMENT_COMPLETION,
            CompletionOptions(trigger_characters=[" ", "[", ",", "("]),
        )
        def completions(
            ls: "FellowshipLanguageServer", params: CompletionParams
        ) -> CompletionList:
            doc = ls.workspace.documents.get(params.text_document.uri)
            if doc is None:
                return CompletionList(is_incomplete=False, items=[])
            workspace_sources = {
                d.path: d.source
                for d in ls.workspace.documents.values()
                if getattr(d, "path", None)
            }
            items = get_completions(
                doc.source,
                params.position.line,
                params.position.character,
                file_path=getattr(doc, "path", None),
                workspace_sources=workspace_sources,
            )
            return CompletionList(is_incomplete=False, items=items)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fellowship textX-LS language server"
    )
    parser.add_argument("--tcp", action="store_true", help="Use TCP server")
    parser.add_argument("--ws", action="store_true", help="Use WebSocket server")
    parser.add_argument("--stdio", action="store_true", help="Use STDIO (default)")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host")
    parser.add_argument("--port", type=int, default=8080, help="Bind port")
    parser.add_argument(
        "--restart-on-close",
        action="store_true",
        help="Restart server when client disconnects",
    )
    return parser


def main(argv: Optional[Iterable[str]] = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    use_stdio = args.stdio or not (args.tcp or args.ws)

    while True:
        server = FellowshipLanguageServer()
        if args.tcp:
            server.start_tcp(args.host, args.port)
        elif args.ws:
            server.start_ws(args.host, args.port)
        elif use_stdio:
            server.start_io()
        if not args.restart_on_close:
            break


if __name__ == "__main__":
    main()
