import re

pattern = r"""(?i)\bMessageDigest\s*\.\s*getInstance\s*\(\s*["'](?:MD5|SHA-?1)["']"""

code = 'MessageDigest.getInstance("MD5");'

match = re.search(pattern, code)

print("MATCH" if match else "NO MATCH")
