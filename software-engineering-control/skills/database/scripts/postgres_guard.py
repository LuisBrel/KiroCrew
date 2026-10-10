#!/usr/bin/env python3
"""Static PostgreSQL read-only query-plan guard. Never connects to a database."""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import sys
from pathlib import Path


RULES = {
    "PG001": (
        "ERROR", "Database must be PostgreSQL 14 or newer.",
        "This skill's parser and controls are PostgreSQL-specific.",
        "Use database_engine postgresql and a verified server_version >= 14.",
    ),
    "PG002": (
        "ERROR", "Required query-plan metadata is missing or invalid.",
        "Purpose, adapter, scope, sensitivity, date, SQL, and parameters make access auditable.",
        "Complete the named field from assets/templates/query-plan.json.",
    ),
    "PG003": (
        "ERROR", "Read-only posture is not verified.",
        "A static SQL check is not a permission boundary; a superuser or BYPASSRLS role "
        "ignores grants and RLS and can switch read-only off.",
        "Connect as a dedicated NOSUPERUSER NOBYPASSRLS SELECT-only role and record "
        "role_superuser=false, role_bypassrls=false and transaction_read_only from that session.",
    ),
    "PG004": (
        "ERROR", "Timeout or row cap is outside the safe bound.",
        "Bounded execution prevents accidental scans, blocking, and oversized disclosure.",
        "Use statement_timeout_ms 1..30000, lock_timeout_ms 1..5000, max_rows 1..1000.",
    ),
    "PG005": (
        "ERROR", "Credential or connection secret appears in the plan.",
        "Plans can be retained and reviewed; credentials never belong in them.",
        "Remove passwords, tokens, DSNs, connection strings, and secret-bearing URIs.",
    ),
    "PG006": (
        "ERROR", "Output handling is incompatible with data sensitivity.",
        "Restricted data should be aggregated or locally redacted, not returned as raw rows.",
        "Use aggregate-only or local-redacted for restricted data.",
    ),
    "SQL001": (
        "ERROR", "SQL is empty, malformed, or not an allowed statement shape.",
        "Only SELECT, WITH ... SELECT, and non-ANALYZE EXPLAIN are accepted.",
        "Fix the syntax and use one allowed read-only statement.",
    ),
    "SQL002": (
        "ERROR", "More than one SQL statement is present.",
        "One review and one result cap must map to one statement.",
        "Submit one statement; a trailing semicolon is allowed.",
    ),
    "SQL003": (
        "ERROR", "Write, DDL, administration, or session-control keyword found.",
        "Data-modifying CTEs and admin commands are writes even when an outer SELECT exists.",
        "Remove the operation; this skill is read-only.",
    ),
    "SQL004": (
        "ERROR", "SELECT INTO is not allowed.",
        "PostgreSQL SELECT INTO creates a table.",
        "Return rows with SELECT and a bounded LIMIT.",
    ),
    "SQL005": (
        "ERROR", "EXPLAIN ANALYZE is not allowed.",
        "ANALYZE executes the statement; plain EXPLAIN only plans it.",
        "Remove ANALYZE and execution-related EXPLAIN options.",
    ),
    "SQL006": (
        "ERROR", "Row-locking clause is not allowed.",
        "FOR UPDATE/SHARE variants acquire locks and are unnecessary for analysis.",
        "Remove the FOR locking clause.",
    ),
    "SQL007": (
        "ERROR", "Unsafe PostgreSQL function found.",
        "Server-file, backend, dblink, sequence, config, sleep, and advisory-lock functions have side effects or expose sensitive state.",
        "Remove the function and use ordinary relational reads.",
    ),
    "SQL008": (
        "ERROR", "Sensitive PostgreSQL catalog found.",
        "Role hashes and user-mapping options can expose credentials or access topology.",
        "Use non-sensitive metadata views such as information_schema.columns.",
    ),
    "SQL009": (
        "ERROR", "Row-returning query lacks a bounded outer LIMIT or exceeds the cap.",
        "UI pagination is not a server-side disclosure limit.",
        "Add numeric LIMIT/FETCH FIRST at the outer level within max_rows.",
    ),
    "SQL010": (
        "ERROR", "Query references a relation outside approved_scope.",
        "Relation allowlisting enforces the user's explicit data boundary.",
        "Remove the relation or obtain a new approved scope and revalidate.",
    ),
    "SQL011": (
        "ERROR", "SELECT * is not allowed.",
        "Named columns minimize disclosure and survive schema growth; count(*) remains allowed.",
        "List only the columns needed for the question.",
    ),
    "SQL012": (
        "ERROR", "SQL placeholder has no plan parameter.",
        "Missing parameters encourage string interpolation or an execution-time surprise.",
        "Add the named parameter outside SQL; never interpolate it into the string.",
    ),
    "SQL013": (
        "ERROR", "SQL calls a function that was not reviewed.",
        "User-defined, extension, and unfamiliar functions can write, call external systems, or expand output.",
        "Use a known pure function or list the reviewed function explicitly in reviewed_functions.",
    ),
}

ADAPTERS = {"dbhub", "existing-read-only-client", "local-export", "manual"}
SENSITIVITY = {"public", "internal", "restricted"}
OUTPUT_HANDLING = {"aggregate-only", "local-redacted", "raw-local"}
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
IDENT_START = re.compile(r"[A-Za-z_]")
IDENT_PART = re.compile(r"[A-Za-z0-9_$]")
BLOCKED_WORDS = {
    "insert", "update", "delete", "merge", "copy",
    "create", "alter", "drop", "truncate", "grant", "revoke",
    "vacuum", "analyze", "reindex", "cluster", "refresh", "comment",
    "security", "call", "do",
    "begin", "commit", "rollback", "savepoint", "release", "set", "reset",
    "discard", "prepare", "execute", "deallocate", "listen", "notify",
    "unlisten", "lock", "checkpoint",
    # ANALYSE is PostgreSQL's other spelling of ANALYZE; TABLE x is SELECT * FROM x and
    # would bypass the relation, scope and implicit-* checks (R14 SEC-2, SEC-3).
    "analyse", "table",
}
UNSAFE_FUNCTIONS = {
    "pg_sleep", "pg_read_file", "pg_read_binary_file", "pg_ls_dir",
    "pg_stat_file", "pg_terminate_backend", "pg_cancel_backend",
    "pg_sleep_for", "pg_sleep_until", "pg_reload_conf", "pg_rotate_logfile",
    "pg_log_backend_memory_contexts", "pg_promote", "pg_create_restore_point",
    "pg_switch_wal", "pg_wal_replay_pause", "pg_wal_replay_resume",
    "pg_logical_emit_message", "pg_notify", "pg_export_snapshot",
    "pg_create_physical_replication_slot", "pg_create_logical_replication_slot",
    "pg_drop_replication_slot", "pg_replication_slot_advance",
    "pg_copy_physical_replication_slot", "pg_copy_logical_replication_slot",
    "pg_backup_start", "pg_backup_stop", "pg_start_backup", "pg_stop_backup",
    "pg_sync_replication_slots", "pg_import_system_collations",
    "pg_ls_logdir", "pg_ls_waldir", "pg_ls_archive_statusdir", "pg_ls_tmpdir",
    "lo_import", "lo_export", "lo_create", "lo_unlink", "lo_put",
    "set_config", "setseed", "nextval", "setval",
}
UNSAFE_FUNCTION_PREFIXES = (
    "dblink", "pg_advisory_", "pg_try_advisory_", "pg_stat_reset",
    "pg_replication_origin_", "lo_",
)
SENSITIVE_CATALOGS = {
    "pg_authid", "pg_shadow", "pg_user_mapping", "pg_user_mappings",
    "user_mapping_options",
}
SAFE_FUNCTIONS = {
    "abs", "array_agg", "avg", "bit_and", "bit_or", "bool_and", "bool_or",
    "btrim", "cardinality", "cast", "ceil", "ceiling", "char_length",
    "coalesce", "concat", "concat_ws", "count", "date_bin", "date_part",
    "date_trunc", "decode", "encode", "every", "exp", "floor", "format",
    "format_type", "generate_series", "greatest", "json_agg",
    "json_array_length", "json_build_array", "json_build_object",
    "json_extract_path", "json_extract_path_text", "json_object_agg",
    "json_typeof", "jsonb_agg", "jsonb_array_length", "jsonb_build_array",
    "jsonb_build_object", "jsonb_extract_path", "jsonb_extract_path_text",
    "jsonb_object_agg", "jsonb_typeof", "least", "left", "length", "ln",
    "log", "lower", "lpad", "ltrim", "max", "md5", "min", "mod",
    "nullif", "octet_length", "overlay", "pg_typeof", "position", "power",
    "quote_ident", "quote_literal", "quote_nullable", "regexp_count",
    "regexp_instr", "regexp_like", "regexp_match", "regexp_matches",
    "regexp_replace", "regexp_split_to_array", "regexp_split_to_table",
    "repeat", "replace", "reverse", "right", "round", "row_number",
    "rpad", "rtrim", "sha224", "sha256", "sha384", "sha512", "sign",
    "split_part", "sqrt", "string_agg", "strpos", "substr", "substring",
    "sum", "to_char", "to_date", "to_json", "to_jsonb", "to_number",
    "to_timestamp", "translate", "trim", "trunc", "unnest", "upper",
    "width_bucket",
}
FUNCTION_SYNTAX = {
    "all", "any", "array", "as", "case", "cube", "exists", "explain",
    "extract", "filter", "group", "in", "materialized", "not", "on", "only",
    "over", "rollup", "row", "select", "sets", "some", "using", "values",
    # Reserved words that may precede "(" without being a call (R14 SEC-4).
    "from", "where", "and", "or", "join", "lateral", "when", "then", "else",
    "by", "having", "union", "intersect", "except", "distinct", "is", "like",
    "ilike", "between", "with", "recursive",
}
TYPE_MODIFIERS = {
    "bit", "char", "character", "decimal", "interval", "numeric", "time",
    "timestamp", "varbit", "varchar",
}
SECRET_KEYS = {
    "password", "passwd", "secret", "token", "api_key", "apikey", "dsn",
    "connection_string", "connection_uri", "database_url",
}
SECRET_URI = re.compile(r"postgres(?:ql)?://[^/\s:@]*:[^@\s]+@", re.IGNORECASE)
SECRET_TEXT = re.compile(r"(?:\bpassword\s*=|[?&]password=)", re.IGNORECASE)
FUNCTION_NAME = re.compile(
    r"^(?:[A-Za-z_][A-Za-z0-9_$]*\.)?[A-Za-z_][A-Za-z0-9_$]*$")


class Token:
    __slots__ = ("kind", "value", "line", "col")

    def __init__(self, kind, value, line, col):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col

    def lower(self):
        return self.value.lower() if self.kind == "word" else self.value

    def __repr__(self):
        return "Token(%r,%r,%d,%d)" % (self.kind, self.value, self.line, self.col)


def finding(rule, message, token=None):
    line = token.line if token else 1
    col = token.col if token else 1
    severity, _, _, fix = RULES[rule]
    return (severity, rule, line, col, message, fix)


def advance_position(text, line, col):
    lines = text.split("\n")
    if len(lines) == 1:
        return line, col + len(text)
    return line + len(lines) - 1, len(lines[-1]) + 1


def tokenize(sql):
    """Return (tokens, error). Strings/comments are tokens or skipped, not code."""
    tokens = []
    i = 0
    line = 1
    col = 1
    length = len(sql)
    while i < length:
        ch = sql[i]
        start_line, start_col = line, col
        if ch.isspace():
            line, col = advance_position(ch, line, col)
            i += 1
            continue
        if sql.startswith("--", i):
            end = sql.find("\n", i + 2)
            if end < 0:
                end = length
            segment = sql[i:end]
            line, col = advance_position(segment, line, col)
            i = end
            continue
        if sql.startswith("/*", i):
            depth = 1
            j = i + 2
            while j < length and depth:
                if sql.startswith("/*", j):
                    depth += 1
                    j += 2
                elif sql.startswith("*/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            if depth:
                return tokens, ("unterminated block comment", start_line, start_col)
            segment = sql[i:j]
            line, col = advance_position(segment, line, col)
            i = j
            continue
        if (ch in {"E", "e"} and i + 1 < length and sql[i + 1] == "'"
                and (i == 0 or not IDENT_PART.match(sql[i - 1]))):
            j = i + 2
            while j < length:
                if sql[j] == "\\":
                    j += 2
                    continue
                if sql[j] == "'":
                    if j + 1 < length and sql[j + 1] == "'":
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            else:
                return tokens, ("unterminated escape string",
                                start_line, start_col)
            segment = sql[i:j]
            tokens.append(Token("string", segment, start_line, start_col))
            line, col = advance_position(segment, line, col)
            i = j
            continue
        if ch == "'":
            j = i + 1
            while j < length:
                if sql[j] == "'":
                    if j + 1 < length and sql[j + 1] == "'":
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            else:
                return tokens, ("unterminated string", start_line, start_col)
            segment = sql[i:j]
            tokens.append(Token("string", segment, start_line, start_col))
            line, col = advance_position(segment, line, col)
            i = j
            continue
        if ch == '"':
            j = i + 1
            value = []
            while j < length:
                if sql[j] == '"':
                    if j + 1 < length and sql[j + 1] == '"':
                        value.append('"')
                        j += 2
                        continue
                    j += 1
                    break
                value.append(sql[j])
                j += 1
            else:
                return tokens, ("unterminated quoted identifier", start_line, start_col)
            segment = sql[i:j]
            tokens.append(Token("qident", "".join(value), start_line, start_col))
            line, col = advance_position(segment, line, col)
            i = j
            continue
        if ch == "$":
            tag_match = re.match(r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$", sql[i:])
            if tag_match:
                tag = tag_match.group(0)
                end = sql.find(tag, i + len(tag))
                if end < 0:
                    return tokens, ("unterminated dollar-quoted string",
                                    start_line, start_col)
                j = end + len(tag)
                segment = sql[i:j]
                tokens.append(Token("string", segment, start_line, start_col))
                line, col = advance_position(segment, line, col)
                i = j
                continue
            positional = re.match(r"\$\d+", sql[i:])
            if positional:
                value = positional.group(0)
                tokens.append(Token("placeholder", value, start_line, start_col))
                i += len(value)
                col += len(value)
                continue
        if (ch == ":" and i + 1 < length and sql[i + 1] != ":"
                and (i == 0 or sql[i - 1] != ":")
                and IDENT_START.match(sql[i + 1])):
            j = i + 2
            while j < length and IDENT_PART.match(sql[j]):
                j += 1
            value = sql[i + 1:j]
            tokens.append(Token("placeholder", value, start_line, start_col))
            col += j - i
            i = j
            continue
        if IDENT_START.match(ch):
            j = i + 1
            while j < length and IDENT_PART.match(sql[j]):
                j += 1
            value = sql[i:j]
            tokens.append(Token("word", value.lower(), start_line, start_col))
            col += j - i
            i = j
            continue
        if ch.isdigit():
            j = i + 1
            while j < length and (sql[j].isdigit() or sql[j] == "."):
                j += 1
            value = sql[i:j]
            tokens.append(Token("number", value, start_line, start_col))
            col += j - i
            i = j
            continue
        tokens.append(Token("symbol", ch, start_line, start_col))
        i += 1
        col += 1
    return tokens, None


def identifier_value(token):
    if token.kind == "word":
        return token.value.lower()
    if token.kind == "qident":
        return token.value
    return None


def token_depths(tokens):
    depths = []
    depth = 0
    for token in tokens:
        depths.append(depth)
        if token.kind == "symbol" and token.value == "(":
            depth += 1
        elif token.kind == "symbol" and token.value == ")":
            depth = max(0, depth - 1)
    return depths


def parenthesis_error(tokens):
    stack = []
    for token in tokens:
        if token.kind != "symbol":
            continue
        if token.value == "(":
            stack.append(token)
        elif token.value == ")":
            if not stack:
                return "unmatched closing parenthesis", token
            stack.pop()
    if stack:
        return "unclosed opening parenthesis", stack[-1]
    return None


def split_statements(tokens):
    statements = []
    current = []
    for token in tokens:
        if token.kind == "symbol" and token.value == ";":
            if current:
                statements.append(current)
                current = []
        else:
            current.append(token)
    if current:
        statements.append(current)
    return statements


def has_sequence(tokens, words):
    values = [token.value if token.kind == "word" else None for token in tokens]
    size = len(words)
    return any(values[i:i + size] == list(words)
               for i in range(max(0, len(values) - size + 1)))


def select_star_token(tokens, depths):
    for i, token in enumerate(tokens):
        if token.kind != "word" or token.value != "select":
            continue
        depth = depths[i]
        j = i + 1
        while j < len(tokens):
            current = tokens[j]
            if depths[j] == depth and current.kind == "word" and current.value == "from":
                break
            if depths[j] == depth and current.kind == "symbol" and current.value == "*":
                return current
            j += 1
    return None


def select_into_token(tokens, depths):
    for i, token in enumerate(tokens):
        if token.kind != "word" or token.value != "select":
            continue
        depth = depths[i]
        for j in range(i + 1, len(tokens)):
            current = tokens[j]
            if depths[j] != depth:
                continue
            if current.kind == "word" and current.value == "from":
                break
            if current.kind == "word" and current.value == "into":
                return current
    return None


def outer_limit(tokens, depths):
    candidates = []
    for i, token in enumerate(tokens):
        if depths[i] != 0 or token.kind != "word":
            continue
        if token.value == "limit":
            if i + 1 < len(tokens):
                candidates.append((i + 1, {"offset", "for"}))
        elif (token.value == "fetch" and i + 2 < len(tokens)
              and tokens[i + 1].kind == "word"
              and tokens[i + 1].value in {"first", "next"}):
            candidates.append((i + 2, {"row", "rows"}))
    if not candidates:
        return None, None
    index, followers = candidates[-1]
    token = tokens[index]
    if token.kind != "number" or not re.match(r"^\d+$", token.value):
        return token, None
    # LIMIT 1+999999 or LIMIT 1e9 (tokenised as 1, e9) is an expression PostgreSQL
    # evaluates in full: accept the value only when the clause ends right after it.
    if index + 1 < len(tokens):
        after = tokens[index + 1]
        if not ((after.kind == "symbol" and after.value in {";", ")"})
                or (after.kind == "word" and after.value in followers)):
            return token, None
    return token, int(token.value)


def skip_parenthesized(tokens, start):
    if (start >= len(tokens) or tokens[start].kind != "symbol"
            or tokens[start].value != "("):
        return None
    depth = 1
    i = start + 1
    while i < len(tokens):
        if tokens[i].kind == "symbol":
            if tokens[i].value == "(":
                depth += 1
            elif tokens[i].value == ")":
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    return None


def cte_name_indexes(tokens):
    indexes = set()
    depths = token_depths(tokens)
    for with_index, token in enumerate(tokens):
        if token.kind != "word" or token.value != "with":
            continue
        base_depth = depths[with_index]
        i = with_index + 1
        if (i < len(tokens) and tokens[i].kind == "word"
                and tokens[i].value == "recursive"):
            i += 1
        while i < len(tokens):
            if identifier_value(tokens[i]) is None or depths[i] != base_depth:
                break
            indexes.add(i)
            i += 1
            if (i < len(tokens) and tokens[i].kind == "symbol"
                    and tokens[i].value == "("):
                next_index = skip_parenthesized(tokens, i)
                if next_index is None:
                    break
                i = next_index
            if (i >= len(tokens) or tokens[i].kind != "word"
                    or tokens[i].value != "as" or depths[i] != base_depth):
                break
            i += 1
            if (i < len(tokens) and tokens[i].kind == "word"
                    and tokens[i].value == "not"):
                i += 1
            if (i < len(tokens) and tokens[i].kind == "word"
                    and tokens[i].value == "materialized"):
                i += 1
            if (i >= len(tokens) or tokens[i].kind != "symbol"
                    or tokens[i].value != "(" or depths[i] != base_depth):
                break
            next_index = skip_parenthesized(tokens, i)
            if next_index is None:
                break
            i = next_index
            if (i < len(tokens) and tokens[i].kind == "symbol"
                    and tokens[i].value == "," and depths[i] == base_depth):
                i += 1
                continue
            break
    return indexes


def function_calls(tokens):
    calls = []
    cte_indexes = cte_name_indexes(tokens)
    for i, token in enumerate(tokens[:-1]):
        name = identifier_value(token)
        if (name is None or tokens[i + 1].kind != "symbol"
                or tokens[i + 1].value != "("):
            continue
        base_name = name.lower()
        cast_modifier = (
            i >= 2 and tokens[i - 1].kind == "symbol"
            and tokens[i - 1].value == ":" and tokens[i - 2].kind == "symbol"
            and tokens[i - 2].value == ":"
        )
        if (i in cte_indexes or (token.kind == "word" and base_name in FUNCTION_SYNTAX)
                or base_name in TYPE_MODIFIERS or cast_modifier
                or (i > 0 and tokens[i - 1].kind == "word"
                    and tokens[i - 1].value == "as")):
            continue
        full_name = name
        if (i >= 2 and tokens[i - 1].kind == "symbol"
                and tokens[i - 1].value == "."
                and identifier_value(tokens[i - 2]) is not None):
            full_name = identifier_value(tokens[i - 2]) + "." + name
        calls.append((full_name, token))
    return calls


def cte_scopes(tokens):
    """Return (name, start, end, base_depth) for parsed WITH definitions."""
    scopes = []
    depths = token_depths(tokens)
    for with_index, token in enumerate(tokens):
        if token.kind != "word" or token.value != "with":
            continue
        base_depth = depths[with_index]
        i = with_index + 1
        if i < len(tokens) and tokens[i].kind == "word" and tokens[i].value == "recursive":
            i += 1
        definitions = []
        while i < len(tokens):
            name = identifier_value(tokens[i])
            if name is None or depths[i] != base_depth:
                break
            i += 1
            if i < len(tokens) and tokens[i].kind == "symbol" and tokens[i].value == "(":
                next_index = skip_parenthesized(tokens, i)
                if next_index is None:
                    break
                i = next_index
            if (i >= len(tokens) or tokens[i].kind != "word"
                    or tokens[i].value != "as" or depths[i] != base_depth):
                break
            i += 1
            if i < len(tokens) and tokens[i].kind == "word" and tokens[i].value == "not":
                i += 1
            if (i < len(tokens) and tokens[i].kind == "word"
                    and tokens[i].value == "materialized"):
                i += 1
            if (i >= len(tokens) or tokens[i].kind != "symbol"
                    or tokens[i].value != "(" or depths[i] != base_depth):
                break
            next_index = skip_parenthesized(tokens, i)
            if next_index is None:
                break
            definitions.append(name)
            i = next_index
            if (i < len(tokens) and tokens[i].kind == "symbol"
                    and tokens[i].value == "," and depths[i] == base_depth):
                i += 1
                continue
            break
        if not definitions:
            continue
        scope_end = len(tokens)
        if base_depth > 0:
            for j in range(i, len(tokens)):
                if (tokens[j].kind == "symbol" and tokens[j].value == ")"
                        and depths[j] == base_depth):
                    scope_end = j
                    break
        for name in definitions:
            scopes.append((name, with_index, scope_end, base_depth))
    return scopes


def is_cte_reference(name, index, depth, scopes):
    return any(
        cte_name == name and start <= index < end and depth >= base_depth
        for cte_name, start, end, base_depth in scopes
    )


def relation_after(tokens, start):
    """Return one relation after FROM/JOIN/comma, or None for subqueries/functions."""
    j = start
    saw_only = False
    while j < len(tokens) and tokens[j].kind == "word" and tokens[j].value in {
        "lateral", "only"
    }:
        saw_only = saw_only or tokens[j].value == "only"
        j += 1
    if j >= len(tokens):
        return None
    if tokens[j].kind == "symbol" and tokens[j].value == "(":
        if not saw_only or j + 1 >= len(tokens):
            return None
        j += 1
    first_token = tokens[j]
    first = identifier_value(first_token)
    if first is None:
        return None
    end = j + 1
    if (end + 1 < len(tokens) and tokens[end].kind == "symbol"
            and tokens[end].value == "."
            and identifier_value(tokens[end + 1]) is not None):
        first = first + "." + identifier_value(tokens[end + 1])
        end += 2
    if (end < len(tokens) and tokens[end].kind == "symbol"
            and tokens[end].value == "("):
        return None
    return first, first_token


def relations(tokens):
    names = []
    ctes = cte_scopes(tokens)
    depths = token_depths(tokens)
    active_from_depths = set()
    end_clauses = {
        "where", "group", "having", "window", "order", "limit", "offset",
        "fetch", "union", "intersect", "except", "for", "returning",
    }
    for i, token in enumerate(tokens):
        depth = depths[i]
        if token.kind == "symbol" and token.value == ")":
            active_from_depths.discard(depth)
            continue
        if token.kind == "word" and token.value in end_clauses:
            active_from_depths.discard(depth)
            continue
        should_parse = False
        if token.kind == "word" and token.value == "from":
            active_from_depths.add(depth)
            should_parse = True
        elif token.kind == "word" and token.value == "join":
            active_from_depths.add(depth)
            should_parse = True
        elif (token.kind == "symbol" and token.value == ","
              and depth in active_from_depths):
            should_parse = True
        if not should_parse:
            continue
        parsed = relation_after(tokens, i + 1)
        if (parsed is not None
                and not is_cte_reference(parsed[0], i, depth, ctes)):
            names.append(parsed)
    return names


def validate_sql(sql, max_rows=1000, approved_scope=None, parameters=None,
                 reviewed_functions=None):
    out = []
    if not isinstance(sql, str) or not sql.strip():
        return [finding("SQL001", "SQL is empty")]
    tokens, error = tokenize(sql)
    if error:
        return [finding("SQL001", error[0],
                        Token("error", "", error[1], error[2]))]
    structure_error = parenthesis_error(tokens)
    if structure_error:
        return [finding("SQL001", structure_error[0], structure_error[1])]
    statements = split_statements(tokens)
    if len(statements) != 1:
        return [finding("SQL002", "found %d statements" % len(statements))]
    statement = statements[0]
    code = [token for token in statement if token.kind != "string"]
    if not code or code[0].kind != "word" or code[0].value not in {
        "select", "with", "explain"
    }:
        out.append(finding("SQL001", "first keyword must be SELECT, WITH, or EXPLAIN",
                           code[0] if code else None))
        return out
    if code[0].value == "with" and not any(
        token.kind == "word" and token.value == "select" for token in code
    ):
        out.append(finding("SQL001", "WITH statement has no SELECT", code[0]))
    if code[0].value == "explain" and not any(
        token.kind == "word" and token.value in {"select", "with"} for token in code
    ):
        out.append(finding("SQL001", "EXPLAIN does not contain SELECT/WITH", code[0]))

    for token in code:
        if token.kind == "word" and token.value in BLOCKED_WORDS:
            if token.value in ("analyze", "analyse") and code[0].value == "explain":
                continue
            out.append(finding("SQL003", "blocked keyword %s" % token.value.upper(),
                               token))

    if code[0].value == "explain":
        for token in code:
            if token.kind == "word" and token.value in ("analyze", "analyse"):
                out.append(finding("SQL005", "EXPLAIN contains ANALYZE", token))

    depths = token_depths(code)
    into = select_into_token(code, depths)
    if into:
        out.append(finding("SQL004", "SELECT INTO found", into))

    locking_sequences = [
        ("for", "update"), ("for", "share"), ("for", "no", "key", "update"),
        ("for", "key", "share"),
    ]
    for words in locking_sequences:
        if has_sequence(code, words):
            token = next(t for t in code if t.kind == "word" and t.value == "for")
            out.append(finding("SQL006", "row-locking clause %s" %
                               " ".join(words).upper(), token))
            break

    reviewed = {
        value.lower() for value in reviewed_functions
        if isinstance(value, str)
    } if isinstance(reviewed_functions, list) else set()
    for name, token in function_calls(code):
        base_name = name.split(".")[-1].lower()
        if (base_name in UNSAFE_FUNCTIONS
                or any(base_name.startswith(prefix)
                       for prefix in UNSAFE_FUNCTION_PREFIXES)):
            out.append(finding("SQL007", "unsafe function %s()" % name, token))
        elif name.lower() in reviewed or (base_name in reviewed and "." not in name):
            continue
        elif (token.kind != "word" or base_name not in SAFE_FUNCTIONS
              or ("." in name and not name.lower().startswith("pg_catalog."))):
            # A quoted or schema-qualified call can be a user function named like a
            # built-in (evil.lower, "Lower"): it must be reviewed by its full name.
            out.append(finding("SQL013", "unreviewed function %s()" % name, token))

    for name, token in relations(code):
        if name.split(".")[-1].lower() in SENSITIVE_CATALOGS:
            out.append(finding("SQL008", "sensitive catalog %s" % name, token))

    if code[0].value != "explain":
        limit_token, limit_value = outer_limit(code, depths)
        if limit_value is None:
            out.append(finding("SQL009", "no numeric outer LIMIT/FETCH",
                               limit_token or code[0]))
        elif limit_value is not None and (
            type(max_rows) is not int or limit_value > max_rows
        ):
            out.append(finding("SQL009", "query limit %d exceeds max_rows %r" %
                               (limit_value, max_rows), limit_token))

    star = select_star_token(code, depths)
    if star:
        out.append(finding("SQL011", "SELECT * found", star))

    if approved_scope is not None:
        allowed = set(approved_scope)
        for name, token in relations(code):
            if name not in allowed:
                out.append(finding("SQL010", "%s is not in approved_scope" % name,
                                   token))

    if parameters is not None:
        supplied = (
            {str(key) for key in parameters}
            if isinstance(parameters, dict) else set()
        )
        for token in code:
            if token.kind != "placeholder":
                continue
            if token.value.startswith("$"):
                present = token.value in supplied or token.value[1:] in supplied
            else:
                present = token.value in supplied
            if not present:
                out.append(finding(
                    "SQL012", "missing parameter %s" %
                    (token.value if token.value.startswith("$")
                     else ":" + token.value), token))
    return out


def valid_date(value):
    if not isinstance(value, str) or not ISO_DATE.match(value):
        return False
    try:
        dt.datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def contains_secret(value, key=""):
    if key.lower() in SECRET_KEYS:
        return True
    if isinstance(value, dict):
        return any(contains_secret(item, str(name)) for name, item in value.items())
    if isinstance(value, list):
        return any(contains_secret(item) for item in value)
    return isinstance(value, str) and (bool(SECRET_URI.search(value))
                                       or (key.lower() != "sql" and bool(SECRET_TEXT.search(value))))


def validate_plan(plan):
    out = []
    if not isinstance(plan, dict):
        return [finding("PG002", "query plan is not a JSON object")]
    engine = str(plan.get("database_engine", "")).lower()
    version = str(plan.get("server_version", ""))
    match = re.match(r"^(\d+)(?:\.\d+)?", version)
    if engine != "postgresql" or not match or int(match.group(1)) < 14:
        out.append(finding("PG001", "database_engine=%r server_version=%r" %
                           (plan.get("database_engine"), plan.get("server_version"))))
    required_strings = ("database_label", "purpose", "sql")
    for key in required_strings:
        if not isinstance(plan.get(key), str) or not plan.get(key).strip():
            out.append(finding("PG002", "missing or empty field: %s" % key))
    if plan.get("adapter") not in ADAPTERS:
        out.append(finding("PG002", "invalid adapter %r" % plan.get("adapter")))
    adapter_rung = plan.get("adapter_rung")
    if type(adapter_rung) is not int or adapter_rung not in (1, 2, 3, 4):
        out.append(finding("PG002", "adapter_rung must be 1..4"))
    if not valid_date(plan.get("as_of")):
        out.append(finding("PG002", "as_of must be a real ISO date"))
    scope = plan.get("approved_scope")
    if (not isinstance(scope, list) or not scope
            or any(not isinstance(item, str) or not item.strip() for item in scope)):
        out.append(finding("PG002", "approved_scope must be a non-empty string list"))
        scope = []
    if plan.get("sensitivity") not in SENSITIVITY:
        out.append(finding("PG002", "invalid sensitivity %r" %
                           plan.get("sensitivity")))
    if plan.get("output_handling") not in OUTPUT_HANDLING:
        out.append(finding("PG002", "invalid output_handling %r" %
                           plan.get("output_handling")))
    if not isinstance(plan.get("parameters"), dict):
        out.append(finding("PG002", "parameters must be an object"))

    reviewed_functions = plan.get("reviewed_functions")
    if (not isinstance(reviewed_functions, list)
            or any(not isinstance(name, str) or not FUNCTION_NAME.match(name)
                   for name in reviewed_functions)
            or (isinstance(reviewed_functions, list)
                and len(reviewed_functions) != len(set(reviewed_functions)))):
        out.append(finding(
            "PG002", "reviewed_functions must be a unique function-name list"))
        reviewed_functions = []

    if plan.get("role_read_only") is not True:
        out.append(finding("PG003", "role_read_only is not true"))
    if plan.get("transaction_read_only") is not True:
        out.append(finding("PG003", "transaction_read_only is not true"))
    # A superuser ignores GRANTs and can SET default_transaction_read_only = off;
    # BYPASSRLS ignores row-level security. Either voids every other PG003 control.
    for key, column in (("role_superuser", "rolsuper"), ("role_bypassrls", "rolbypassrls")):
        if plan.get(key) is not False:
            out.append(finding("PG003", "%s must be false, verified from pg_roles.%s"
                               % (key, column)))
    statement_timeout = plan.get("statement_timeout_ms")
    lock_timeout = plan.get("lock_timeout_ms")
    max_rows = plan.get("max_rows")
    if type(statement_timeout) is not int or not 1 <= statement_timeout <= 30000:
        out.append(finding("PG004", "statement_timeout_ms=%r" % statement_timeout))
    if type(lock_timeout) is not int or not 1 <= lock_timeout <= 5000:
        out.append(finding("PG004", "lock_timeout_ms=%r" % lock_timeout))
    if type(max_rows) is not int or not 1 <= max_rows <= 1000:
        out.append(finding("PG004", "max_rows=%r" % max_rows))
    if contains_secret(plan):
        out.append(finding("PG005", "secret-bearing key or URI detected"))
    if (plan.get("sensitivity") == "restricted"
            and plan.get("output_handling") == "raw-local"):
        out.append(finding("PG006", "restricted data cannot use raw-local"))

    out.extend(validate_sql(
        plan.get("sql", ""),
        max_rows=max_rows if type(max_rows) is int else 1000,
        approved_scope=scope,
        parameters=plan.get("parameters"),
        reviewed_functions=reviewed_functions,
    ))
    return out


def print_findings(findings):
    for severity, rule, line, col, message, fix in findings:
        print("%s  %s  %d:%d  %s" % (severity, rule, line, col, message))
        print("  fix: %s" % fix)


def load_text(path):
    if path == "-":
        return sys.stdin.read().lstrip("\ufeff")
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ValueError("cannot read %s: %s" % (path, exc))


def load_json(path):
    text = load_text(path)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("invalid JSON at %d:%d: %s" %
                         (exc.lineno, exc.colno, exc.msg))


VALID_PLAN = {
    "database_engine": "postgresql", "server_version": "15.6",
    "database_label": "analytics-read-replica", "adapter": "dbhub",
    "adapter_rung": 1, "purpose": "Count subscriptions", "as_of": "2026-07-29",
    "approved_scope": ["analytics.subscription_daily"],
    "sensitivity": "internal", "output_handling": "aggregate-only",
    "role_read_only": True, "transaction_read_only": True,
    "role_superuser": False, "role_bypassrls": False,
    "statement_timeout_ms": 10000, "lock_timeout_ms": 1000, "max_rows": 100,
    "sql": (
        "SELECT plan, count(*) AS n FROM analytics.subscription_daily "
        "WHERE snapshot_date >= :start_date GROUP BY plan LIMIT 50;"
    ),
    "parameters": {"start_date": "2026-07-01"},
    "reviewed_functions": [],
}


def self_test():
    passed = 0
    failed = 0

    def check(name, condition, detail=""):
        nonlocal passed, failed
        if condition:
            passed += 1
            print("PASS  %s" % name)
        else:
            failed += 1
            print("FAIL  %s%s" % (name, ": " + detail if detail else ""))

    def sql_rules(sql, max_rows=100, scope=None, params=None, reviewed=None):
        return {item[1] for item in validate_sql(
            sql, max_rows, scope, params, reviewed)}

    def plan_rules(plan):
        return {item[1] for item in validate_plan(plan)}

    check("valid plan passes", not validate_plan(copy.deepcopy(VALID_PLAN)),
          str(validate_plan(copy.deepcopy(VALID_PLAN))))

    plan_cases = []
    bad = copy.deepcopy(VALID_PLAN); bad["database_engine"] = "mysql"; plan_cases.append(("engine", bad, "PG001"))
    bad = copy.deepcopy(VALID_PLAN); bad["purpose"] = ""; plan_cases.append(("metadata", bad, "PG002"))
    bad = copy.deepcopy(VALID_PLAN); bad["role_read_only"] = False; plan_cases.append(("role", bad, "PG003"))
    bad = copy.deepcopy(VALID_PLAN); bad["role_superuser"] = True; plan_cases.append(("superuser", bad, "PG003"))
    bad = copy.deepcopy(VALID_PLAN); del bad["role_superuser"]; plan_cases.append(("superuser unverified", bad, "PG003"))
    bad = copy.deepcopy(VALID_PLAN); bad["role_bypassrls"] = True; plan_cases.append(("bypassrls", bad, "PG003"))
    bad = copy.deepcopy(VALID_PLAN); del bad["role_bypassrls"]; plan_cases.append(("bypassrls unverified", bad, "PG003"))
    bad = copy.deepcopy(VALID_PLAN); bad["max_rows"] = 1001; plan_cases.append(("cap", bad, "PG004"))
    bad = copy.deepcopy(VALID_PLAN); bad["adapter_rung"] = True; plan_cases.append(("boolean rung", bad, "PG002"))
    bad = copy.deepcopy(VALID_PLAN); bad["max_rows"] = True; plan_cases.append(("boolean cap", bad, "PG004"))
    bad = copy.deepcopy(VALID_PLAN); bad["reviewed_functions"] = ["bad name"]; plan_cases.append(
        ("reviewed functions", bad, "PG002"))
    bad = copy.deepcopy(VALID_PLAN); bad["password"] = "secret"; plan_cases.append(("credential", bad, "PG005"))
    bad = copy.deepcopy(VALID_PLAN); bad["sensitivity"] = "restricted"; bad["output_handling"] = "raw-local"; plan_cases.append(("handling", bad, "PG006"))
    for name, value, rule in plan_cases:
        got = plan_rules(value)
        check(name + " fires " + rule, rule in got, str(sorted(got)))

    safe = (
        "SELECT plan, count(*) FROM analytics.subscription_daily "
        "GROUP BY plan LIMIT 50;"
    )
    check("safe bounded select passes",
          not validate_sql(safe, 100, ["analytics.subscription_daily"], {}))
    check("scalar aggregate still needs a limit",
          "SQL009" in sql_rules("SELECT count(*) FROM analytics.subscription_daily",
                                 100, ["analytics.subscription_daily"], {}))
    check("plain explain needs no limit",
          not validate_sql("EXPLAIN SELECT id FROM public.accounts",
                           100, ["public.accounts"], {}))
    check("delete in string is data",
          "SQL003" not in sql_rules("SELECT 'DELETE FROM x' AS text LIMIT 1"))
    check("delete in comment is ignored",
          "SQL003" not in sql_rules("SELECT 1 -- DELETE FROM x\nLIMIT 1"))
    check("quoted delete identifier is not a keyword",
          "SQL003" not in sql_rules('SELECT "delete" FROM public.accounts LIMIT 1'))
    check("dollar quote is data",
          "SQL003" not in sql_rules("SELECT $$DELETE FROM x$$ AS text LIMIT 1"))
    check("escape string keeps escaped quote as data",
          "SQL003" not in sql_rules("SELECT E'it\\'s DELETE' AS text LIMIT 1"))
    check("count star is allowed",
          "SQL011" not in sql_rules("SELECT count(*) FROM public.accounts LIMIT 1"))
    check("PostgreSQL cast is not a named parameter",
          "SQL012" not in sql_rules(
              "SELECT id::text FROM public.accounts LIMIT 1",
              100, ["public.accounts"], {}))

    sql_cases = [
        ("malformed", "SELECT 'x", "SQL001"),
        ("unclosed parenthesis", "SELECT (1 LIMIT 1", "SQL001"),
        ("unmatched parenthesis", "SELECT 1) LIMIT 1", "SQL001"),
        ("multiple", "SELECT 1 LIMIT 1; SELECT 2 LIMIT 1", "SQL002"),
        ("write cte", "WITH x AS (DELETE FROM public.a RETURNING *) SELECT id FROM x LIMIT 1", "SQL003"),
        ("select into", "SELECT id INTO temp_ids FROM public.a LIMIT 1", "SQL004"),
        ("explain analyze", "EXPLAIN ANALYZE SELECT id FROM public.a LIMIT 1", "SQL005"),
        ("row lock", "SELECT id FROM public.a LIMIT 1 FOR UPDATE", "SQL006"),
        ("unsafe function", "SELECT pg_sleep(1) LIMIT 1", "SQL007"),
        ("unsafe admin function", "SELECT pg_reload_conf() LIMIT 1", "SQL007"),
        ("sensitive catalog", "SELECT rolname FROM pg_catalog.pg_authid LIMIT 1", "SQL008"),
        ("unreviewed function", "SELECT analytics.metric() LIMIT 1", "SQL013"),
        ("unbounded", "SELECT id FROM public.a", "SQL009"),
        ("over cap", "SELECT id FROM public.a LIMIT 101", "SQL009"),
        ("star", "SELECT * FROM public.a LIMIT 1", "SQL011"),
    ]
    for name, sql, rule in sql_cases:
        got = sql_rules(sql)
        check(name + " fires " + rule, rule in got, str(sorted(got)))
    check("scope blocks other relation",
          "SQL010" in sql_rules("SELECT id FROM private.a LIMIT 1", 100,
                                ["public.a"], {}))
    check("scope accepts approved relation",
          "SQL010" not in sql_rules("SELECT id FROM public.a LIMIT 1", 100,
                                    ["public.a"], {}))
    check("comma join cannot bypass scope",
          "SQL010" in sql_rules(
              "SELECT a.id FROM public.a a, private.b b LIMIT 1", 100,
              ["public.a"], {}))
    check("comma join accepts two approved relations",
          "SQL010" not in sql_rules(
              "SELECT a.id FROM public.a a, public.b b LIMIT 1", 100,
              ["public.a", "public.b"], {}))
    only_rules = sql_rules(
        "SELECT id FROM ONLY (private.a) LIMIT 1", 100, ["public.a"], {})
    check("ONLY parenthesis cannot bypass scope",
          "SQL010" in only_rules and "SQL013" not in only_rules,
          str(sorted(only_rules)))
    check("CTE alias is not mistaken for an external relation",
          "SQL010" not in sql_rules(
              "WITH recent AS (SELECT id FROM public.a LIMIT 10) SELECT id FROM recent LIMIT 10",
              100, ["public.a"], {}))
    check("CTE column list and MATERIALIZED form pass scope",
          not ({"SQL010", "SQL013"} & sql_rules(
              "WITH recent(id) AS MATERIALIZED (SELECT id FROM public.a LIMIT 10) SELECT id FROM recent LIMIT 10",
              100, ["public.a"], {})))
    check("inner CTE cannot hide unauthorized outer table",
          "SQL010" in sql_rules(
              "SELECT id FROM secret WHERE EXISTS (WITH secret AS (SELECT 1 AS x) SELECT x FROM secret LIMIT 1) LIMIT 1",
              100, ["public.a"], {}))
    check("missing named parameter",
          "SQL012" in sql_rules("SELECT id FROM public.a WHERE id=:id LIMIT 1",
                                100, ["public.a"], {}))
    check("supplied named parameter",
          "SQL012" not in sql_rules("SELECT id FROM public.a WHERE id=:id LIMIT 1",
                                    100, ["public.a"], {"id": 7}))
    check("missing positional parameter",
          "SQL012" in sql_rules("SELECT id FROM public.a WHERE id=$1 LIMIT 1",
                                 100, ["public.a"], {}))
    check("supplied positional parameter",
          "SQL012" not in sql_rules("SELECT id FROM public.a WHERE id=$1 LIMIT 1",
                                     100, ["public.a"], {"1": 7}))
    custom = "SELECT analytics.metric(id) FROM public.a LIMIT 1"
    check("reviewed custom function passes function gate",
          "SQL013" not in sql_rules(
              custom, 100, ["public.a"], {}, ["analytics.metric"]))
    check("set-returning function is bounded",
          not validate_sql("SELECT generate_series(1, 10) LIMIT 5", 10, [], {}))
    check("set-returning function without limit is rejected",
          "SQL009" in sql_rules("SELECT generate_series(1, 10)"))

    total = passed + failed
    print("\n%d cases, %d passed, %d failed" % (total, passed, failed))
    print("RESULT: %s" % ("PASS" if failed == 0 else "FAIL"))
    return 0 if failed == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Guard PostgreSQL read-only query plans without connecting.")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--list-rules", action="store_true")
    parser.add_argument("--explain", metavar="RULE_ID")
    sub = parser.add_subparsers(dest="command")
    check_plan = sub.add_parser("check", help="validate a JSON query plan")
    check_plan.add_argument("plan", help="plan file, or - for stdin")
    check_sql = sub.add_parser("check-sql", help="validate SQL syntax policy only")
    check_sql.add_argument("sql_file", help="SQL file, or - for stdin")
    check_sql.add_argument("--max-rows", type=int, default=1000)
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.list_rules:
        for rule in sorted(RULES):
            print("%s  %s  %s" % (RULES[rule][0], rule, RULES[rule][1]))
        return 0
    if args.explain:
        if args.explain not in RULES:
            print("error: unknown rule %s" % args.explain, file=sys.stderr)
            return 2
        severity, summary, rationale, fix = RULES[args.explain]
        print("%s %s\n%s\nFix: %s" % (severity, summary, rationale, fix))
        return 0
    if not args.command:
        parser.print_usage(sys.stderr)
        return 2
    try:
        if args.command == "check":
            findings = validate_plan(load_json(args.plan))
        else:
            if not 1 <= args.max_rows <= 1000:
                print("error: --max-rows must be 1..1000", file=sys.stderr)
                return 2
            findings = validate_sql(load_text(args.sql_file), args.max_rows)
    except (TypeError, AttributeError) as exc:
        print("error: invalid input shape: %s" % exc, file=sys.stderr)
        return 2
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    print_findings(findings)
    if findings:
        print("RESULT: FAIL (%d finding%s)" %
              (len(findings), "" if len(findings) == 1 else "s"))
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
