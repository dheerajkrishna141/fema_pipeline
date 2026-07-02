from __future__ import annotations

import re
from collections.abc import Callable

from fema_pipeline.models import Chunk, PipelineConfig

# Paragraph boundary: two or more newlines, or a newline followed by a
# sentence-ending punctuation line. Used to prefer natural split points.
_PARAGRAPH_BOUNDARY = re.compile(r"\n{2,}|(?<=\.)\s*\n")


def split_page_text(
    page_number: int,
    text: str,
    source_doc: str,
    chunk_index_offset: int,
    config: PipelineConfig,
    count_tokens: Callable[[str], int],
) -> list[Chunk]:
    paragraphs = _split_into_paragraphs(text)
    return _build_chunks(
        paragraphs,
        page_number,
        source_doc,
        chunk_index_offset,
        config,
        count_tokens,
    )


def _split_into_paragraphs(text: str) -> list[str]:
    parts = _PARAGRAPH_BOUNDARY.split(text)
    return [p.strip() for p in parts if p.strip()]


def _build_chunks(
    paragraphs: list[str],
    page_number: int,
    source_doc: str,
    chunk_index_offset: int,
    config: PipelineConfig,
    count_tokens: Callable[[str], int],
) -> list[Chunk]:
    chunks: list[Chunk] = []
    buffer: list[str] = []
    buffer_tokens = 0
    char_cursor = 0

    def flush_buffer(buffer: list[str], char_cursor: int) -> Chunk:
        text = " ".join(buffer)
        token_count = count_tokens(text)
        char_end = char_cursor + len(text)
        return Chunk(
            source_doc=source_doc,
            page_number=page_number,
            chunk_index=chunk_index_offset + len(chunks),
            char_start=char_cursor,
            char_end=char_end,
            token_count=token_count,
            text=text,
        )

    for para in paragraphs:
        para_tokens = count_tokens(para)

        if para_tokens > config.chunk_size_tokens:
            if buffer:
                chunks.append(flush_buffer(buffer, char_cursor))
                char_cursor += sum(len(p) + 1 for p in buffer)
                buffer, buffer_tokens = _apply_overlap(buffer, config, count_tokens)

            for sub_chunk in _split_long_paragraph(
                para,
                page_number,
                source_doc,
                chunk_index_offset + len(chunks),
                config,
                count_tokens,
                char_cursor,
            ):
                chunks.append(sub_chunk)
                char_cursor = sub_chunk.char_end
            continue

        if buffer_tokens + para_tokens > config.chunk_size_tokens:
            chunks.append(flush_buffer(buffer, char_cursor))
            char_cursor += sum(len(p) + 1 for p in buffer)
            buffer, buffer_tokens = _apply_overlap(buffer, config, count_tokens)

        buffer.append(para)
        buffer_tokens += para_tokens

    if buffer:
        chunks.append(flush_buffer(buffer, char_cursor))

    return chunks


def _apply_overlap(
    buffer: list[str],
    config: PipelineConfig,
    count_tokens: Callable[[str], int],
) -> tuple[list[str], int]:
    overlap: list[str] = []
    overlap_tokens = 0
    for para in reversed(buffer):
        para_tokens = count_tokens(para)
        if overlap_tokens + para_tokens > config.overlap_tokens:
            break
        overlap.insert(0, para)
        overlap_tokens += para_tokens
    return overlap, overlap_tokens


def _split_long_paragraph(
    text: str,
    page_number: int,
    source_doc: str,
    chunk_index_offset: int,
    config: PipelineConfig,
    count_tokens: Callable[[str], int],
    char_cursor: int,
) -> list[Chunk]:
    words = text.split()
    chunks: list[Chunk] = []
    buffer: list[str] = []
    buffer_tokens = 0

    for word in words:
        word_tokens = count_tokens(word)
        if buffer_tokens + word_tokens > config.chunk_size_tokens and buffer:
            chunk_text = " ".join(buffer)
            char_end = char_cursor + len(chunk_text)
            chunks.append(
                Chunk(
                    source_doc=source_doc,
                    page_number=page_number,
                    chunk_index=chunk_index_offset + len(chunks),
                    char_start=char_cursor,
                    char_end=char_end,
                    token_count=count_tokens(chunk_text),
                    text=chunk_text,
                )
            )
            char_cursor = char_end + 1
            overlap_words = _overlap_words(buffer, config, count_tokens)
            buffer = overlap_words
            buffer_tokens = count_tokens(" ".join(buffer))

        buffer.append(word)
        buffer_tokens += word_tokens

    if buffer:
        chunk_text = " ".join(buffer)
        chunks.append(
            Chunk(
                source_doc=source_doc,
                page_number=page_number,
                chunk_index=chunk_index_offset + len(chunks),
                char_start=char_cursor,
                char_end=char_cursor + len(chunk_text),
                token_count=count_tokens(chunk_text),
                text=chunk_text,
            )
        )

    return chunks


def _overlap_words(
    words: list[str],
    config: PipelineConfig,
    count_tokens: Callable[[str], int],
) -> list[str]:
    overlap: list[str] = []
    overlap_tokens = 0
    for word in reversed(words):
        word_tokens = count_tokens(word)
        if overlap_tokens + word_tokens > config.overlap_tokens:
            break
        overlap.insert(0, word)
        overlap_tokens += word_tokens
    return overlap
