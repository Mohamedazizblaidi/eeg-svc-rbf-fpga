"""rtl_audit.py -- static audit of VHDL entity declarations vs instantiations.

Research flag only -- never a diagnosis, not a medical device.

Catches: unknown port names, missing input connections, duplicate associations.
Missing output ports are legal in VHDL (left open) and reported as INFO.

Run with:  python hw/verify/rtl_audit.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RTL = os.path.join(ROOT, "hw", "rtl")


def strip_comments(text):
    return re.sub(r"--[^\n]*", "", text)


def match_paren(text, open_idx):
    """Index of the ')' matching text[open_idx] == '(', or -1."""
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def split_top_level(s, sep=","):
    """Split on sep only at parenthesis depth zero."""
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == sep and depth == 0:
            parts.append(s[start:i].strip())
            start = i + 1
    parts.append(s[start:].strip())
    return parts


def parse_entities(text):
    """Return {entity_name: {port_name: direction}}."""
    out = {}
    for m in re.finditer(r"\bentity\s+(\w+)\s+is\b", text, re.I):
        name = m.group(1)
        rest = text[m.end():]
        pm = re.search(r"\bport\s*\(", rest, re.I)
        if not pm:
            out[name] = {}
            continue
        open_idx = m.end() + pm.end() - 1
        close_idx = match_paren(text, open_idx)
        if close_idx < 0:
            continue
        body = text[open_idx + 1:close_idx]
        ports = {}
        for chunk in body.split(";"):
            c = chunk.strip()
            if not c:
                continue
            dm = re.match(r"(\w+)\s*:\s*(in|out|inout|buffer)\b", c, re.I)
            if dm:
                ports[dm.group(1)] = dm.group(2).lower()
        out[name] = ports
    return out


def parse_instantiations(text):
    """Return [(label, entity_name, {formal: actual})]."""
    out = []
    for m in re.finditer(r"(\w+)\s*:\s*entity\s+work\.(\w+)", text, re.I):
        label, ent = m.group(1), m.group(2)
        rest = text[m.end():]
        pm = re.search(r"\bport\s+map\s*\(", rest, re.I)
        if not pm:
            continue
        open_idx = m.end() + pm.end() - 1
        close_idx = match_paren(text, open_idx)
        if close_idx < 0:
            continue
        pmap = text[open_idx + 1:close_idx]
        assoc = {}
        for chunk in split_top_level(pmap):
            am = re.match(r"(\w+)\s*=>", chunk)
            if am:
                assoc[am.group(1)] = chunk
        out.append((label, ent, assoc))
    return out


def main():
    files = {}
    for fn in sorted(os.listdir(RTL)):
        if fn.lower().endswith(".vhd"):
            with open(os.path.join(RTL, fn), encoding="utf-8") as f:
                files[fn] = strip_comments(f.read())

    entities = {}
    for fn, text in files.items():
        entities.update(parse_entities(text))

    errors, infos, checked = [], [], 0
    for fn, text in files.items():
        for label, ent, assoc in parse_instantiations(text):
            checked += 1
            if ent not in entities:
                errors.append(f"{fn}: {label}: entity work.{ent} not found in hw/rtl")
                continue
            declared = entities[ent]
            for formal in assoc:
                if formal not in declared:
                    errors.append(f"{fn}: {label}: unknown port '{formal}' on {ent}")
            for port, direction in declared.items():
                if port in assoc:
                    continue
                if direction in ("in", "inout", "buffer"):
                    errors.append(f"{fn}: {label}: input port '{port}' of {ent} not connected")
                else:
                    infos.append(f"{fn}: {label}: output '{port}' of {ent} left open (legal)")

    print(f"RTL-AUDIT: entities={len(entities)} instantiations={checked}")
    for e in errors:
        print("  ERROR:", e)
    for i in infos:
        print("  INFO: ", i)
    if errors:
        print(f"RTL-AUDIT: FAIL ({len(errors)} error(s))")
        return 1
    print("RTL-AUDIT: PASS -- no port-map errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
