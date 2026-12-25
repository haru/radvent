"""Configuration: a restricted YAML subset parser, bundled defaults and validation."""

import re
from pathlib import Path

PHASE_KEYS = (
    "specify", "clarify", "plan", "tasks", "analyze",
    "analyze-fix", "implement", "review", "review-fix", "commit-message",
)
USER_CONFIG_REL = Path(".specify") / "extensions" / "orchestrator" / "orchestrator-config.yml"
CONFIG_NAME = "orchestrator-config.yml"
MAX_FIX_ITERATIONS_LIMIT = 10
INHERIT = "inherit"


class YamlError(ValueError):
    """Raised for YAML the restricted parser cannot read. Message: ``line N: reason``."""

    def __init__(self, line, reason):
        super().__init__(f"line {line}: {reason}")
        self.line = line
        self.reason = reason


class ConfigError(Exception):
    """Raised when the bundled defaults cannot be loaded."""


def _strip_comment(text):
    """Remove a trailing ``# comment`` that is outside quotes."""
    quote = None
    for i, ch in enumerate(text):
        if quote:
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "#" and (i == 0 or text[i - 1] in " \t"):
            return text[:i]
    return text


def _parse_scalar(token, lineno):
    token = token.strip()
    if token == "":
        return None
    if token[0] in "&*!|>@`%" or token.startswith("{"):
        raise YamlError(lineno, "unsupported YAML construct")
    if token[0] in "'\"":
        if len(token) < 2 or token[-1] != token[0]:
            raise YamlError(lineno, "unterminated quoted string")
        return token[1:-1]
    if token.startswith("["):
        if not token.endswith("]"):
            raise YamlError(lineno, "unterminated flow list")
        inner = token[1:-1].strip()
        if not inner:
            return []
        items = []
        for part in _split_flow(inner, lineno):
            value = _parse_scalar(part, lineno)
            if value is None or isinstance(value, (list, dict)):
                raise YamlError(lineno, "unsupported YAML construct")
            items.append(value)
        return items
    low = token.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"[+-]?\d+", token):
        return int(token)
    return token


def _split_flow(inner, lineno):
    parts, buf, quote = [], [], None
    for ch in inner:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in ("'", '"'):
            quote = ch
            buf.append(ch)
        elif ch == ",":
            parts.append("".join(buf))
            buf = []
        elif ch in "[]{}":
            raise YamlError(lineno, "unsupported YAML construct")
        else:
            buf.append(ch)
    if quote:
        raise YamlError(lineno, "unterminated quoted string")
    parts.append("".join(buf))
    return parts


def parse_yaml_subset(text):
    """Parse nested mappings of scalars and flow lists.

    Returns ``(data, lines)`` where ``lines`` maps each key path (a tuple) to its
    1-based line number. Raises :class:`YamlError` on anything outside the subset.
    """
    root = {}
    lines = {}
    # Each frame: [indent of its keys (None until the first key), mapping, path].
    stack = [[None, root, ()]]
    pending = None  # (key, indent, mapping, path) of a key whose value is on deeper lines
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if raw.strip() == "" or raw.lstrip().startswith("#"):
            continue
        leading = raw[: len(raw) - len(raw.lstrip())]
        if "\t" in leading:
            raise YamlError(lineno, "tab characters are not allowed for indentation")
        if raw.strip() in ("---", "...") or raw.startswith("--- "):
            raise YamlError(lineno, "unsupported YAML construct")
        body = _strip_comment(raw).rstrip()
        if body.strip() == "":
            continue
        indent = len(body) - len(body.lstrip(" "))
        content = body.strip()
        if content.startswith("- ") or content == "-":
            raise YamlError(lineno, "unsupported YAML construct")
        match = re.match(r"""^("[^"]*"|'[^']*'|[^\s:'"#][^:]*?)\s*:(?:\s+(.*))?$""", content)
        if not match:
            raise YamlError(lineno, "expected 'key: value'")
        key = match.group(1)
        if key[0] in "'\"":
            key = key[1:-1]
        elif key[0] in "&*!|>{[":
            raise YamlError(lineno, "unsupported YAML construct")
        value_text = match.group(2)

        if pending is not None:
            pkey, pindent, pmap, ppath = pending
            pending = None
            if indent > pindent:
                child = {}
                pmap[pkey] = child
                stack.append([indent, child, ppath + (pkey,)])
        while len(stack) > 1 and indent < stack[-1][0]:
            stack.pop()
        frame = stack[-1]
        if frame[0] is None:
            frame[0] = indent
        if indent != frame[0]:
            raise YamlError(lineno, "inconsistent indentation")
        _, mapping, path = frame
        if key in mapping:
            raise YamlError(lineno, f"duplicate key '{key}'")
        lines[path + (key,)] = lineno
        if value_text is None or value_text.strip() == "":
            mapping[key] = None
            pending = (key, indent, mapping, path)
        else:
            mapping[key] = _parse_scalar(value_text, lineno)
    return root, lines


def load_defaults(ext_root):
    """Read the ``defaults:`` block of the bundled ``extension.yml``."""
    manifest = Path(ext_root) / "extension.yml"
    try:
        text = manifest.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(f"Cannot read {manifest}: {exc}")
    block = []
    inside = False
    for raw in text.splitlines():
        if raw.startswith("defaults:"):
            inside = True
            block.append("")
            continue
        if inside:
            if raw.strip() and not raw.startswith((" ", "#")):
                break
            block.append(raw)
    if not inside:
        raise ConfigError("extension.yml has no 'defaults:' block")
    try:
        data, _ = parse_yaml_subset("\n".join(block))
    except YamlError as exc:
        raise ConfigError(f"extension.yml defaults {exc}")
    return data


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_defaults(config, supported):
    """Problems in the bundled defaults themselves (a packaging bug, reported like config errors)."""
    errors = []
    models = config["models"]
    for phase in PHASE_KEYS:
        if phase not in models:
            errors.append(f"extension.yml defaults: no model for phase '{phase}'")
        elif models[phase] != INHERIT and models[phase] not in supported:
            errors.append(f"extension.yml defaults: models.{phase} = {models[phase]!r} is not a supported model")
    limit = config["review"].get("max_fix_iterations")
    if not _is_int(limit) or not 0 <= limit <= MAX_FIX_ITERATIONS_LIMIT:
        errors.append("extension.yml defaults: review.max_fix_iterations must be an integer between "
                      f"0 and {MAX_FIX_ITERATIONS_LIMIT}")
    return errors


def load_config(project_root, ext_root):
    """Load defaults, overlay the user's file and validate everything.

    Returns ``(config, errors)``. ``errors`` lists every problem found (never just
    the first); when it is non-empty ``config`` must not be used.
    """
    defaults = load_defaults(ext_root)
    supported = list(defaults.get("supported_models") or [])
    config = {
        "models": dict(defaults.get("models") or {}),
        "review": dict(defaults.get("review") or {}),
    }
    errors = _check_defaults(config, supported)
    user_path = Path(project_root) / USER_CONFIG_REL
    if not user_path.is_file():
        return config, errors

    
    try:
        data, lines = parse_yaml_subset(user_path.read_text(encoding="utf-8"))
    except YamlError as exc:
        return config, [f"{CONFIG_NAME} {exc}"]
    except (OSError, UnicodeDecodeError) as exc:
        return config, [f"{CONFIG_NAME}: cannot read file ({exc})"]

    allowed_models = supported + [INHERIT]
    for key, value in data.items():
        if key == "models":
            if value is None:
                continue
            if not isinstance(value, dict):
                errors.append(f"{CONFIG_NAME} line {lines[('models',)]}: 'models' must be a mapping")
                continue
            for phase, model in value.items():
                if phase not in PHASE_KEYS:
                    errors.append(f"models.{phase}: unknown phase (valid: {', '.join(PHASE_KEYS)})")
                elif isinstance(model, (dict, list)) or model not in allowed_models:
                    errors.append(
                        f"models.{phase} = {model!r}: unsupported model "
                        f"(supported: {', '.join(allowed_models)})"
                    )
                else:
                    config["models"][phase] = model
        elif key == "review":
            if value is None:
                continue
            if not isinstance(value, dict):
                errors.append(f"{CONFIG_NAME} line {lines[('review',)]}: 'review' must be a mapping")
                continue
            for name, item in value.items():
                if name != "max_fix_iterations":
                    errors.append(f"{CONFIG_NAME} line {lines[('review', name)]}: unknown key 'review.{name}'")
                elif not _is_int(item) or not 0 <= item <= MAX_FIX_ITERATIONS_LIMIT:
                    errors.append(
                        f"review.max_fix_iterations = {item!r}: must be an integer between "
                        f"0 and {MAX_FIX_ITERATIONS_LIMIT}"
                    )
                else:
                    config["review"]["max_fix_iterations"] = item
        else:
            errors.append(f"{CONFIG_NAME} line {lines[(key,)]}: unknown key '{key}'")
    return config, errors
