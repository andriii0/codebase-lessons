"""Answer an author's question using only the selected Git blobs."""

from pathlib import Path

from ..model_client import ChatClient
from .models import AnalysisDraft, Citation, Claim, CodeAnalysis, Excerpt
from .prompt import build_messages
from .snapshot import read_snapshot


def _excerpt(citation: Citation, sources: dict[str, list[str]]) -> Excerpt:
    if citation.path not in sources:
        raise ValueError(f"Citation refers to an unselected file: {citation.path}")
    lines = sources[citation.path]
    if citation.end_line > len(lines):
        raise ValueError(
            f"Invalid citation {citation.path}:{citation.start_line}-{citation.end_line} "
            f"(file has {len(lines)} lines)"
        )
    return Excerpt(
        **citation.model_dump(),
        excerpt="\n".join(lines[citation.start_line - 1:citation.end_line]),
    )


def analyze_code(
    repo: Path, revision: str, question: str, files: list[str], client: ChatClient
) -> CodeAnalysis:
    question = question.strip()
    if not question:
        raise ValueError("Supply a non-empty question.")
    return analyze_snapshot(read_snapshot(repo, revision, files), revision, question, client)


def analyze_snapshot(
    sources: dict[str, list[str]], revision: str, question: str, client: ChatClient
) -> CodeAnalysis:
    response = client.complete(
        build_messages(question, sources), "code_analysis", AnalysisDraft.model_json_schema()
    )
    draft = AnalysisDraft.model_validate_json(response)
    claims = [
        Claim(id=f"C{i}", text=claim.text, citations=[_excerpt(c, sources) for c in claim.citations])
        for i, claim in enumerate(draft.claims, 1)
    ]
    return CodeAnalysis(
        revision=revision.lower(), files=list(sources), question=question, model=client.model,
        claims=claims, open_questions=draft.open_questions,
    )
