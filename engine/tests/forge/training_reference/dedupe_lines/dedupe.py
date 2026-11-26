def dedupe(lines, ignore_case=False):
    seen, out = set(), []
    for line in lines:
        key = line.strip().lower() if ignore_case else line.strip()
        if key not in seen:
            seen.add(key)
            out.append(line)
    return out
