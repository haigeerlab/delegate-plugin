#!/usr/bin/env python3
"""Safe reading and strict validation for --decisions-file (spec/review-decisions.md).

Decisions are author-declared untrusted data: only fixed diagnostic codes are
raised; file paths and raw text are never echoed.
"""
import hashlib
import json
import os
import stat

from claude_review import unique_object
from review_context import ContextError

SCHEMA_VERSION = 1
MAX_BYTES = 32768
MAX_ITEMS = 50
DISPOSITIONS = ('rejected', 'accepted_tradeoff', 'deferred')
TOP_FIELDS = {'schema_version', 'decisions'}
REQUIRED_FIELDS = {'topic', 'decision', 'reason'}
OPTIONAL_FIELDS = {'finding_title', 'finding_index'}
MAX_TOPIC_CHARS = 200
MAX_REASON_CHARS = 1000
MAX_FINDING_TITLE_CHARS = 200
MAX_FINDING_INDEX = 100


def _unreadable():
    return ContextError('decisions_file_unreadable')


def _invalid():
    return ContextError('decisions_file_invalid')


def _validate_text(value, limit):
    if not isinstance(value, str) or not value.strip() or not 1 <= len(value) <= limit:
        raise _invalid()
    return value


def _validate_item(item):
    if not isinstance(item, dict):
        raise _invalid()
    keys = set(item)
    if not (REQUIRED_FIELDS <= keys <= (REQUIRED_FIELDS | OPTIONAL_FIELDS)):
        raise _invalid()
    disposition = item.get('decision')
    if not isinstance(disposition, str) or disposition not in DISPOSITIONS:
        raise _invalid()
    cleaned = {
        'topic': _validate_text(item.get('topic'), MAX_TOPIC_CHARS),
        'decision': disposition,
        'reason': _validate_text(item.get('reason'), MAX_REASON_CHARS),
    }
    if 'finding_title' in item:
        cleaned['finding_title'] = _validate_text(item['finding_title'], MAX_FINDING_TITLE_CHARS)
    if 'finding_index' in item:
        index = item['finding_index']
        if type(index) is not int or not 1 <= index <= MAX_FINDING_INDEX:
            raise _invalid()
        cleaned['finding_index'] = index
    return cleaned


def load(path):
    """Read, validate, and return (raw_bytes_sha256, cleaned_decisions_list)."""
    try:
        info = os.lstat(path)
    except OSError:
        raise _unreadable() from None
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
        raise _unreadable()
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, 'rb') as handle:
            opened = os.fstat(handle.fileno())
            if not stat.S_ISREG(opened.st_mode):
                raise _unreadable()
            data = handle.read(MAX_BYTES + 1)
    except OSError:
        raise _unreadable() from None
    if len(data) > MAX_BYTES or b'\0' in data:
        raise _unreadable()
    try:
        document = json.loads(data.decode('utf-8'), object_pairs_hook=unique_object)
    except (ValueError, UnicodeError, TypeError):
        raise _unreadable() from None
    if not isinstance(document, dict):
        raise _unreadable()
    if (set(document) != TOP_FIELDS
            or type(document.get('schema_version')) is not int
            or document['schema_version'] != SCHEMA_VERSION):
        raise _invalid()
    raw_items = document.get('decisions')
    if not isinstance(raw_items, list) or len(raw_items) > MAX_ITEMS:
        raise _invalid()
    cleaned = [_validate_item(item) for item in raw_items]
    return hashlib.sha256(data).hexdigest(), cleaned


def source(sha256, decisions):
    """Report provenance record: sha256 and count only, never path or text."""
    return {'sha256': sha256, 'count': len(decisions)}
