from pathlib import Path
import re

path = Path("main.py")
content = path.read_text(encoding="utf-8")

pattern = r'"id": "SEC009",\s*"pattern": r""".*?"""'

replacement = '''"id": "SEC009",
        "pattern": r"""(?i)(?:\\b(?:hashlib\\.)?(?:md5|sha1)\\s*\\(|\\bMessageDigest\\s*\\.\\s*getInstance\\s*\\(\\s*["'](?:MD5|SHA-?1)["']\\s*\\))""",'''

updated, count = re.subn(pattern, lambda m: replacement, content, count=1, flags=re.DOTALL)

if count != 1:
    raise SystemExit("SEC009 replacement failed. No changes made.")

path.write_text(updated, encoding="utf-8")
print("SEC009 pattern updated successfully.")
