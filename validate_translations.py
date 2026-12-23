from pathlib import Path
import sys
from app.i18n import ROOT, EN, validate

def unused():
    import ast
    from app.i18n import BASE
    tokens = set()
    for path in [*BASE.glob("*.py"),BASE.parent/"main.py",BASE.parent/"cli.py"]:
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node,ast.Constant) and isinstance(node.value,str):
                tokens.update(node.value.split(";"))
    return sorted(k for k,v in EN.items() if k != "_meta" and k not in tokens
                  and (not isinstance(v,str) or v not in tokens))


if __name__ == "__main__":
    stale = unused()
    for key in stale:
        print("unused",key)
    failed = bool(stale)
    for path in map(Path, sys.argv[1:] or sorted(ROOT.glob("*.json"))):
        data, errors = validate(path, EN)
        print(path.name, max(0, len(data) - 1), "/", len(EN) - 1)
        if errors:
            failed = True
            print("\n".join(errors))
    sys.exit(int(failed))
