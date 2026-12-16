"""Fetched source documents: hashed, optionally saved to data/raw/ (gitignored), and recorded in
`source_documents` by URL + sha256. The raw bytes never go into Postgres."""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from atlas_api.db import SourceDocument
from sqlalchemy import select
from sqlalchemy.orm import Session

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


@dataclass(frozen=True)
class FetchedDocument:
    kind: str
    url: str
    content: bytes
    retrieved_at: datetime
    content_type: str | None = None

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.content).hexdigest()


def save_raw(doc: FetchedDocument, root: Path = RAW_DIR, suffix: str = "") -> Path:
    path = root / doc.kind / f"{doc.retrieved_at:%Y%m%dT%H%M%SZ}_{doc.sha256[:12]}{suffix}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(doc.content)
    return path


def record_document(session: Session, doc: FetchedDocument) -> SourceDocument:
    """Get-or-create: refetching identical content reuses the existing row."""
    existing = session.scalar(
        select(SourceDocument).where(
            SourceDocument.url == doc.url, SourceDocument.sha256 == doc.sha256
        )
    )
    if existing is not None:
        return existing
    row = SourceDocument(
        kind=doc.kind,
        url=doc.url,
        sha256=doc.sha256,
        content_type=doc.content_type,
        byte_size=len(doc.content),
        retrieved_at=doc.retrieved_at,
    )
    session.add(row)
    session.flush()
    return row
