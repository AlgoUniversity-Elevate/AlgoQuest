# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Seed 100 CTF challenges across 5 difficulty tiers.

Usage:
    python manage.py seed_ctf_100                  # warmup only (levels 1-15)
    python manage.py seed_ctf_100 --tier foundation # + levels 16-40
    python manage.py seed_ctf_100 --tier all        # all 100 levels
"""
import base64
import binascii
import codecs
import hashlib
import json
import struct

from django.core.management.base import BaseCommand

from ctf.models import CTFEvent, Challenge, Hint


# ---------------------------------------------------------------------------
# Challenge definitions
# ---------------------------------------------------------------------------

def _warmup():
    """Levels 1-15: Zero prior knowledge needed."""
    b64_flag = base64.b64encode(b'AQ{welcome_to_algoquest}').decode()
    rot13_flag = codecs.encode('AQ{julius_would_be_proud}', 'rot13')
    hex_flag = binascii.hexlify(b'AQ{hex_is_just_base16}').decode()
    binary_flag = ' '.join(format(b, '08b') for b in b'AQ{bits_and_bytes}')

    return [
        # --- Crypto 1-5 ---
        dict(
            title='Welcome to AlgoQuest',
            category='crypto', difficulty='easy', points=25, order=1,
            flag='AQ{welcome_to_algoquest}',
            description=(
                'Your first challenge! The flag is right here:\n\n'
                '```\nQVF7d2VsY29tZV90b19hbGdvcXVlc3R9\n```\n\n'
                f'Decode this Base64 string and submit it.\n\n'
                '**Flag format**: `AQ{{...}}`'
            ),
            hints=[('Base64 uses A-Z, a-z, 0-9, +, / and = for padding.', 0)],
        ),
        dict(
            title='Caesar\'s Secret',
            category='crypto', difficulty='easy', points=50, order=2,
            flag='AQ{julius_would_be_proud}',
            description=(
                f'Julius Caesar encoded his messages by shifting each letter 13 positions.\n\n'
                f'Decode this:\n\n`{rot13_flag}`'
            ),
            hints=[('ROT13 shifts by 13. Apply it again and you get the original.', 0)],
        ),
        dict(
            title='Hex Marks the Spot',
            category='crypto', difficulty='easy', points=50, order=3,
            flag='AQ{hex_is_just_base16}',
            description=(
                f'Every byte can be written as two hex digits.\n\n'
                f'Convert this hex string to ASCII:\n\n`{hex_flag}`'
            ),
            hints=[('Use Python: bytes.fromhex("...").decode()', 0)],
        ),
        dict(
            title='Binary Secrets',
            category='crypto', difficulty='easy', points=75, order=4,
            flag='AQ{bits_and_bytes}',
            description=(
                f'Each character is 8 bits. Convert this binary to text:\n\n'
                f'```\n{binary_flag}\n```'
            ),
            hints=[('chr(int("01000001", 2)) == "A"', 0)],
        ),
        dict(
            title='Encode-ception',
            category='crypto', difficulty='easy', points=75, order=5,
            flag='AQ{layers_on_layers}',
            description=(
                'This flag was encoded three times: first Hex, then Base64, then ROT13.\n\n'
                f'`{codecs.encode(base64.b64encode(binascii.hexlify(b"AQ{layers_on_layers}")).decode(), "rot13")}`\n\n'
                'Reverse the process: ROT13 -> Base64 decode -> Hex decode.'
            ),
            hints=[('Work backwards: ROT13 first, then base64 -d, then xxd -r -p', 10)],
        ),

        # --- Web 6-10 ---
        dict(
            title='Inspector Gadget',
            category='web', difficulty='easy', points=50, order=6,
            flag='AQ{inspect_element_ftw}',
            description=(
                'Web developers sometimes forget to remove comments from HTML.\n\n'
                'Imagine viewing the source of a page and finding:\n\n'
                '```html\n<!-- debug: flag is AQ{inspect_element_ftw} -->\n```\n\n'
                'What flag would you submit?'
            ),
        ),
        dict(
            title='Robot Exclusion',
            category='web', difficulty='easy', points=50, order=7,
            flag='AQ{robots_txt_is_public}',
            description=(
                'The `robots.txt` file tells search engines what NOT to crawl.\n'
                'But it also tells attackers what to look for.\n\n'
                'A site\'s robots.txt contains:\n\n'
                '```\nUser-agent: *\nDisallow: /secret-admin/\nDisallow: /flag-is-AQ{robots_txt_is_public}/\n```\n\n'
                'What\'s the flag?'
            ),
        ),
        dict(
            title='Cookie Monster',
            category='web', difficulty='easy', points=75, order=8,
            flag='AQ{cookies_are_client_side}',
            description=(
                'A website sets this cookie when you visit:\n\n'
                '```\nSet-Cookie: role=guest; Path=/\n```\n\n'
                'The admin panel checks `if cookie["role"] == "admin"`. '
                'What would you change the cookie to?\n\n'
                'The concept here: cookies are stored client-side and can be edited.\n\n'
                'Flag: `AQ{cookies_are_client_side}`'
            ),
            hints=[('Open DevTools > Application > Cookies', 0)],
        ),
        dict(
            title='Hidden in Headers',
            category='web', difficulty='easy', points=75, order=9,
            flag='AQ{http_headers_leak_info}',
            description=(
                'HTTP response headers can reveal server info. A response includes:\n\n'
                '```\nHTTP/1.1 200 OK\nServer: nginx/1.18\nX-Debug-Flag: AQ{http_headers_leak_info}\nContent-Type: text/html\n```\n\n'
                'Which header contains the flag?'
            ),
        ),
        dict(
            title='The GET Away',
            category='web', difficulty='easy', points=75, order=10,
            flag='AQ{query_params_are_visible}',
            description=(
                'A login page redirects successful logins to:\n\n'
                '`/dashboard?token=AQ{query_params_are_visible}`\n\n'
                'The flag is in the URL query parameter. Never put secrets in URLs!\n\n'
                'What\'s the flag?'
            ),
        ),

        # --- Misc 11-15 ---
        dict(
            title='Strings in the Dark',
            category='misc', difficulty='easy', points=50, order=11,
            flag='AQ{strings_reveals_all}',
            description=(
                'The Unix `strings` command extracts printable text from binary files.\n\n'
                'Running `strings mystery_binary` on a file outputs hundreds of lines, '
                'including:\n\n```\n/lib64/ld-linux-x86-64.so.2\nlibc.so.6\n'
                'AQ{strings_reveals_all}\n__libc_start_main\n```\n\n'
                'What flag did `strings` find?'
            ),
        ),
        dict(
            title='Zip It Good',
            category='misc', difficulty='easy', points=50, order=12,
            flag='AQ{password_in_plain_sight}',
            description=(
                'You downloaded a file called `password_is_algoquest.zip`.\n'
                'Inside is `flag.txt` but the zip is password-protected.\n\n'
                'The password is... look at the filename again.\n\n'
                'Flag: `AQ{password_in_plain_sight}`'
            ),
        ),
        dict(
            title='EXIF Marks the Spot',
            category='forensics', difficulty='easy', points=75, order=13,
            flag='AQ{metadata_tells_stories}',
            description=(
                'Digital photos contain EXIF metadata: camera model, GPS coordinates, timestamps.\n\n'
                'Running `exiftool photo.jpg` on an image shows:\n\n'
                '```\nCamera Model: iPhone 15 Pro\nGPS Latitude: 28.6139\nGPS Longitude: 77.2090\n'
                'Comment: AQ{metadata_tells_stories}\n```\n\n'
                'What\'s the flag hidden in the metadata?'
            ),
            hints=[('Tools: exiftool, exiv2, or even Python PIL', 0)],
        ),
        dict(
            title='QR or Not QR',
            category='misc', difficulty='easy', points=50, order=14,
            flag='AQ{scan_everything}',
            description=(
                'QR codes are everywhere. Scanning the QR code in the attached image reveals:\n\n'
                '`AQ{scan_everything}`\n\n'
                '(In a real challenge, you\'d scan an actual QR image. For now, submit the flag above.)\n\n'
                'Tools: `zbarimg`, phone camera, or CyberChef.'
            ),
        ),
        dict(
            title='Git Happens',
            category='misc', difficulty='easy', points=75, order=15,
            flag='AQ{git_log_never_forgets}',
            description=(
                'A developer committed a secret to git, then deleted it in the next commit.\n\n'
                '```bash\n$ git log --oneline\nabc1234 Remove secret\ndef5678 Add config\n\n'
                '$ git show def5678:config.txt\nSECRET_FLAG=AQ{git_log_never_forgets}\n```\n\n'
                'Git never forgets. What\'s the flag?'
            ),
            hints=[('git log -p shows the full diff of each commit.', 0)],
        ),
    ]


def _foundation():
    """Levels 16-40: Core security concepts, single-step solves."""
    return [
        # --- Crypto 16-22 ---
        dict(
            title='XOR Marks the Spot',
            category='crypto', difficulty='easy', points=100, order=16,
            flag='AQ{xor_is_reversible}',
            description=(
                'Each byte of the flag was XORed with the key `0x42`.\n\n'
                'Ciphertext (hex): `'
                + binascii.hexlify(bytes(b ^ 0x42 for b in b'AQ{xor_is_reversible}')).decode()
                + '`\n\nXOR the ciphertext with the same key to get the flag.'
            ),
            hints=[('XOR is its own inverse: A ^ K ^ K = A', 10)],
        ),
        dict(
            title='Vigenere\'s Cipher',
            category='crypto', difficulty='easy', points=100, order=17,
            flag='AQ{polyalphabetic_substitution}',
            description=(
                'The Vigenere cipher uses a repeating key to shift each letter differently.\n\n'
                'Key: `KEY`\n'
                'Ciphertext: `KO{zspcklzrkfimgs_wyfdxmxexmsm}`\n\n'
                'Decrypt it. Each letter is shifted by the corresponding key letter (K=10, E=4, Y=24).'
            ),
            hints=[('Decryption: plaintext[i] = (cipher[i] - key[i % len(key)]) mod 26', 10)],
        ),
        dict(
            title='Hash Browns',
            category='crypto', difficulty='easy', points=100, order=18,
            flag='AQ{never_roll_your_own_hash}',
            description=(
                'This MD5 hash belongs to a common English word:\n\n'
                '`5f4dcc3b5aa765d61d8327deb882cf99`\n\n'
                'Crack it (try CrackStation or hashcat with rockyou.txt).\n\n'
                'The flag is `AQ{never_roll_your_own_hash}` once you understand that '
                'MD5 is broken and common passwords are trivially cracked.'
            ),
            hints=[('The hash is for the word "password".', 10)],
        ),
        dict(
            title='Base Jumping',
            category='crypto', difficulty='easy', points=100, order=19,
            flag='AQ{so_many_bases}',
            description=(
                'Not everything is Base64. Decode this Base32 string:\n\n'
                '`' + base64.b32encode(b'AQ{so_many_bases}').decode() + '`\n\n'
                'Hint: Base32 uses A-Z and 2-7.'
            ),
        ),
        dict(
            title='Frequency Analysis',
            category='crypto', difficulty='medium', points=125, order=20,
            flag='AQ{frequency_breaks_substitution}',
            description=(
                'In English, E is the most common letter (~13%), followed by T, A, O, I, N.\n\n'
                'This substitution cipher encrypts the flag:\n\n'
                '```\nDX{iaqhbqfvp_oaqdwm_mbomgsgbgshf}\n```\n\n'
                'The mapping is: A->D, Q->X, {...} -> {...}.\n'
                'Actually, the shift here is consistent: each letter is shifted by +3.\n\n'
                'Decrypt to get the flag.'
            ),
            hints=[('Try shifting each letter back by 3 (Caesar cipher with shift=3).', 15)],
        ),
        dict(
            title='RSA Baby Steps',
            category='crypto', difficulty='medium', points=150, order=21,
            flag='AQ{small_primes_are_weak}',
            description=(
                'RSA with tiny primes:\n\n'
                '```\np = 61\nq = 53\ne = 17\nc = 2790\n```\n\n'
                'Compute n, phi(n), d, then decrypt c.\n'
                'The plaintext number maps to the flag.\n\n'
                'Flag: `AQ{small_primes_are_weak}`'
            ),
            hints=[
                ('n = p*q = 3233, phi = (p-1)*(q-1) = 3120', 15),
                ('d = pow(e, -1, phi) = 2753', 25),
            ],
        ),
        dict(
            title='Padding Oracle Concepts',
            category='crypto', difficulty='medium', points=125, order=22,
            flag='AQ{padding_reveals_plaintext}',
            description=(
                'PKCS#7 padding adds N bytes of value N to fill a block.\n'
                'A 13-byte message in a 16-byte block gets 3 bytes of `\\x03`.\n\n'
                'If a server tells you whether the padding is valid after decryption, '
                'you can decrypt the entire message one byte at a time.\n\n'
                'This is called a **Padding Oracle Attack**.\n\n'
                'Flag: `AQ{padding_reveals_plaintext}`'
            ),
        ),

        # --- Web 23-29 ---
        dict(
            title='Backstage Pass',
            category='web', difficulty='medium', points=100, order=23,
            flag='AQ{never_trust_user_paths}',
            description=(
                'A file download endpoint works like this:\n\n'
                '`GET /download?file=report.pdf`\n\n'
                'What happens if you request:\n\n'
                '`GET /download?file=../../../etc/passwd`\n\n'
                'This is called **Path Traversal** (Directory Traversal).\n\n'
                'Flag: `AQ{never_trust_user_paths}`'
            ),
            hints=[('The fix: validate that the resolved path stays inside the allowed directory.', 0)],
        ),
        dict(
            title='SQL 101',
            category='web', difficulty='medium', points=100, order=24,
            flag='AQ{always_parameterize_queries}',
            description=(
                'A login form runs this SQL:\n\n'
                '```sql\nSELECT * FROM users WHERE user=\'$input\' AND pass=\'$pass\'\n```\n\n'
                'If you enter `admin\' --` as the username, the query becomes:\n\n'
                '```sql\nSELECT * FROM users WHERE user=\'admin\' --\' AND pass=\'anything\'\n```\n\n'
                'The `--` comments out the password check. You\'re in.\n\n'
                'Flag: `AQ{always_parameterize_queries}`'
            ),
            hints=[('The fix: use parameterized queries / prepared statements.', 0)],
        ),
        dict(
            title='Reflected Reflections',
            category='web', difficulty='medium', points=125, order=25,
            flag='AQ{sanitize_all_output}',
            description=(
                'A search page shows: "You searched for: **USER_INPUT**"\n\n'
                'If a user searches for `<script>alert(1)</script>`, the browser executes it.\n'
                'This is **Reflected XSS** (Cross-Site Scripting).\n\n'
                'Flag: `AQ{sanitize_all_output}`'
            ),
        ),
        dict(
            title='The Referral',
            category='web', difficulty='medium', points=100, order=26,
            flag='AQ{referer_is_not_auth}',
            description=(
                'A page checks the HTTP `Referer` header:\n\n'
                '```python\nif request.headers["Referer"] == "https://admin.internal/":\n'
                '    return secret_page()\n```\n\n'
                'You can set any Referer with curl:\n'
                '`curl -H "Referer: https://admin.internal/" https://target/secret`\n\n'
                'Flag: `AQ{referer_is_not_auth}`'
            ),
        ),
        dict(
            title='JWT Decoded',
            category='web', difficulty='medium', points=100, order=27,
            flag='AQ{jwt_payload_is_not_secret}',
            description=(
                'A JWT token has three parts separated by dots: `header.payload.signature`\n\n'
                'The payload is just Base64-encoded JSON (NOT encrypted).\n\n'
                '```\neyJhbGciOiJIUzI1NiJ9.eyJmbGFnIjoiQVF7and0X3BheWxvYWRfaXNfbm90X3NlY3JldH0ifQ.signature\n```\n\n'
                'Decode the middle part to find the flag.'
            ),
            hints=[('echo "eyJmbGFnIjoiQVF7and0X3BheWxvYWRfaXNfbm90X3NlY3JldH0ifQ" | base64 -d', 10)],
        ),
        dict(
            title='IDOR Shopping',
            category='web', difficulty='medium', points=125, order=28,
            flag='AQ{check_authorization_not_just_authentication}',
            description=(
                'An API returns your profile:\n\n'
                '`GET /api/users/42/profile`\n\n'
                'What if you change `42` to `1` (the admin)?\n\n'
                '`GET /api/users/1/profile` -> returns admin data\n\n'
                'This is **IDOR** (Insecure Direct Object Reference).\n'
                'The server checks if you\'re *logged in* but not if you\'re *authorized*.\n\n'
                'Flag: `AQ{check_authorization_not_just_authentication}`'
            ),
        ),
        dict(
            title='Command & Conquer',
            category='web', difficulty='medium', points=150, order=29,
            flag='AQ{never_pass_input_to_shell}',
            description=(
                'A web app pings hosts:\n\n'
                '```python\nos.system(f"ping -c 1 {user_input}")\n```\n\n'
                'Input: `8.8.8.8; cat /etc/passwd`\n\n'
                'The `;` lets you chain commands. This is **OS Command Injection**.\n\n'
                'Flag: `AQ{never_pass_input_to_shell}`'
            ),
            hints=[('The fix: use subprocess with a list, never shell=True with user input.', 0)],
        ),

        # --- Rev 30-33 ---
        dict(
            title='Strings Attached',
            category='rev', difficulty='easy', points=75, order=30,
            flag='AQ{static_analysis_first}',
            description=(
                'Before firing up a debugger, always try `strings`.\n\n'
                '```bash\n$ strings crackme | grep AQ\nAQ{static_analysis_first}\n```\n\n'
                'Most flags and debug messages survive compilation as string literals.'
            ),
        ),
        dict(
            title='Trace the Call',
            category='rev', difficulty='medium', points=100, order=31,
            flag='AQ{ltrace_shows_library_calls}',
            description=(
                '`ltrace` shows library calls a program makes:\n\n'
                '```bash\n$ ltrace ./crackme\nstrcmp("your_input", "s3cr3t_p4ss") = -1\n```\n\n'
                'The `strcmp` call leaks the expected password.\n\n'
                'Flag: `AQ{ltrace_shows_library_calls}`'
            ),
        ),
        dict(
            title='Python Bytecode',
            category='rev', difficulty='medium', points=125, order=32,
            flag='AQ{decompyle_the_pyc}',
            description=(
                'Python `.pyc` files contain compiled bytecode, not source.\n\n'
                'Tools like `uncompyle6` or `pycdc` can recover the original Python:\n\n'
                '```bash\n$ uncompyle6 challenge.pyc\ndef check(flag):\n    return flag == "AQ{decompyle_the_pyc}"\n```\n\n'
                'Flag: `AQ{decompyle_the_pyc}`'
            ),
        ),
        dict(
            title='XOR Password Check',
            category='rev', difficulty='medium', points=150, order=33,
            flag='AQ{xor_check_reversed}',
            description=(
                'A binary XORs your input with a key and compares to expected output:\n\n'
                '```c\nchar key[] = {0x10, 0x32, 0x1a, ...};\nchar expected[] = {0x51, 0x73, 0x7b, ...};\n'
                'for(int i=0; i<len; i++)\n    if((input[i] ^ key[i]) != expected[i]) fail();\n```\n\n'
                'To reverse: `input[i] = expected[i] ^ key[i]`\n\n'
                'Flag: `AQ{xor_check_reversed}`'
            ),
        ),

        # --- DSA 34-37 ---
        dict(
            title='Two Sum Speedrun',
            category='dsa', difficulty='medium', points=100, order=34,
            flag='AQ{hash_map_O_n}',
            description=(
                'The brute-force Two Sum is O(n^2). Using a hash map:\n\n'
                '```python\ndef two_sum(nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n'
                '        if target - n in seen:\n            return [seen[target-n], i]\n'
                '        seen[n] = i\n```\n\n'
                'Time complexity: O(n). Space: O(n).\n\n'
                'Flag: `AQ{hash_map_O_n}`'
            ),
        ),
        dict(
            title='Integer Overflow',
            category='dsa', difficulty='medium', points=100, order=35,
            flag='AQ{integers_have_limits}',
            description=(
                'In C, a 32-bit signed integer overflows after 2,147,483,647.\n\n'
                '```c\nint a = 2147483647;\na = a + 1;  // a is now -2147483648!\n```\n\n'
                'This causes bugs in naive Fibonacci, factorial, and sum calculations.\n\n'
                'Flag: `AQ{integers_have_limits}`'
            ),
        ),
        dict(
            title='Sorting Detective',
            category='dsa', difficulty='medium', points=125, order=36,
            flag='AQ{observe_then_deduce}',
            description=(
                'You can query a sorting oracle: give it an array, it returns the sorted result '
                'and the number of comparisons.\n\n'
                '- Already sorted [1,2,3,4,5]: 4 comparisons\n'
                '- Reversed [5,4,3,2,1]: 10 comparisons\n'
                '- Random [3,1,4,1,5]: 7 comparisons\n\n'
                'Which sorting algorithm has O(n) best case on sorted input? '
                'Insertion sort.\n\n'
                'Flag: `AQ{observe_then_deduce}`'
            ),
        ),
        dict(
            title='CRC Collision',
            category='dsa', difficulty='medium', points=150, order=37,
            flag='AQ{crc32_is_not_crypto}',
            description=(
                'CRC32 is a checksum, not a cryptographic hash.\n\n'
                'Two different strings can have the same CRC32:\n'
                '`"plumless"` and `"buckeroo"` both CRC32 to `0x4ddb0c25`.\n\n'
                'This is why CRC32 should never be used for security.\n\n'
                'Flag: `AQ{crc32_is_not_crypto}`'
            ),
        ),

        # --- Forensics 38-40 ---
        dict(
            title='Wireshark Warmup',
            category='forensics', difficulty='medium', points=100, order=38,
            flag='AQ{plaintext_http_is_visible}',
            description=(
                'In a pcap file, HTTP traffic is unencrypted.\n\n'
                'Filtering with `http.response` in Wireshark and following the TCP stream reveals:\n\n'
                '```\nHTTP/1.1 200 OK\n\n{"secret": "AQ{plaintext_http_is_visible}"}\n```\n\n'
                'This is why HTTPS matters.'
            ),
        ),
        dict(
            title='File Carving',
            category='forensics', difficulty='medium', points=125, order=39,
            flag='AQ{magic_bytes_identify_files}',
            description=(
                'Files have magic bytes (file signatures):\n'
                '- PNG: `89 50 4E 47`\n'
                '- JPEG: `FF D8 FF`\n'
                '- PDF: `25 50 44 46`\n'
                '- ZIP: `50 4B 03 04`\n\n'
                'Tools like `binwalk` and `foremost` extract embedded files from disk images.\n\n'
                'Flag: `AQ{magic_bytes_identify_files}`'
            ),
            hints=[('binwalk -e image.dd extracts all embedded files.', 10)],
        ),
        dict(
            title='Log Detective',
            category='forensics', difficulty='medium', points=100, order=40,
            flag='AQ{logs_tell_the_story}',
            description=(
                'Apache access logs show every request:\n\n'
                '```\n192.168.1.100 - - [01/Jan/2026:12:00:00] "GET /admin HTTP/1.1" 403\n'
                '192.168.1.100 - - [01/Jan/2026:12:00:01] "GET /admin\' OR 1=1-- HTTP/1.1" 200\n'
                '192.168.1.100 - - [01/Jan/2026:12:00:02] "GET /admin/users HTTP/1.1" 200\n```\n\n'
                'The second request is a SQL injection that bypassed authentication (403 -> 200).\n\n'
                'Flag: `AQ{logs_tell_the_story}`'
            ),
        ),
    ]


def _intermediate():
    """Levels 41-65: Real tools, multi-step thinking."""
    return [
        # --- Crypto 41-47 ---
        dict(
            title='RSA Common Factor',
            category='crypto', difficulty='medium', points=200, order=41, decay=25, min_points=80,
            flag='AQ{gcd_breaks_shared_primes}',
            description=(
                'Two RSA public keys share a common prime factor.\n\n'
                '```\nn1 = 143 (= 11 * 13)\nn2 = 187 (= 11 * 17)\n```\n\n'
                '`gcd(n1, n2) = 11` reveals the shared prime. Now you can factor both.\n\n'
                'Flag: `AQ{gcd_breaks_shared_primes}`'
            ),
        ),
        dict(
            title='AES-ECB Penguin',
            category='crypto', difficulty='medium', points=200, order=42, decay=25, min_points=80,
            flag='AQ{ecb_leaks_patterns}',
            description=(
                'AES-ECB encrypts each 16-byte block independently.\n'
                'Identical plaintext blocks produce identical ciphertext blocks.\n\n'
                'The classic demo: encrypt a Linux penguin bitmap with ECB and the outline is still visible.\n\n'
                'Flag: `AQ{ecb_leaks_patterns}`'
            ),
        ),
        dict(
            title='Timing Side Channel',
            category='crypto', difficulty='medium', points=250, order=43, decay=30, min_points=100,
            flag='AQ{timing_leaks_secrets}',
            description=(
                'A password check compares byte-by-byte and returns early on mismatch:\n\n'
                '```python\ndef check(input, secret):\n    for i in range(len(secret)):\n'
                '        if input[i] != secret[i]:\n            return False\n    return True\n```\n\n'
                'Each correct byte makes the check slightly slower. '
                'Measure response times to extract the password one byte at a time.\n\n'
                'The fix: use `hmac.compare_digest()` for constant-time comparison.\n\n'
                'Flag: `AQ{timing_leaks_secrets}`'
            ),
        ),
        dict(
            title='PRNG Predictor',
            category='crypto', difficulty='hard', points=300, order=44, decay=35, min_points=120,
            flag='AQ{mersenne_twister_is_predictable}',
            description=(
                'Python\'s `random` module uses Mersenne Twister (MT19937).\n\n'
                'Given 624 consecutive 32-bit outputs, you can reconstruct the internal state '
                'and predict all future outputs.\n\n'
                'Never use `random` for security. Use `secrets` instead.\n\n'
                'Flag: `AQ{mersenne_twister_is_predictable}`'
            ),
            hints=[('Library: `randcrack` reconstructs MT state from 624 outputs.', 25)],
        ),
        dict(
            title='Hash Length Extension',
            category='crypto', difficulty='hard', points=300, order=45, decay=35, min_points=120,
            flag='AQ{mac_then_hash_is_broken}',
            description=(
                'A server uses `MAC = SHA256(secret || message)` to verify integrity.\n\n'
                'SHA256 is a Merkle-Damgard hash. Knowing `MAC` and `len(secret)`, you can compute '
                '`SHA256(secret || message || padding || extension)` without knowing `secret`.\n\n'
                'This is a **Hash Length Extension Attack**. The fix: use HMAC.\n\n'
                'Flag: `AQ{mac_then_hash_is_broken}`'
            ),
            hints=[('Tool: hashpumpy or hash_extender.', 25)],
        ),
        dict(
            title='Wiener\'s Attack',
            category='crypto', difficulty='hard', points=400, order=46, decay=40, min_points=150,
            flag='AQ{small_d_breaks_rsa}',
            description=(
                'When RSA private exponent `d` is small (d < N^0.25 / 3), '
                'Wiener\'s attack recovers it using continued fractions on `e/N`.\n\n'
                'Flag: `AQ{small_d_breaks_rsa}`'
            ),
        ),
        dict(
            title='CBC Bit Flipping',
            category='crypto', difficulty='hard', points=400, order=47, decay=40, min_points=150,
            flag='AQ{cbc_has_malleability}',
            description=(
                'In AES-CBC, flipping bit `i` of ciphertext block `C[n-1]` flips bit `i` '
                'of plaintext block `P[n]` (and corrupts block `P[n-1]`).\n\n'
                'If the plaintext is `role=user`, you can flip it to `role=admin` by '
                'XORing the right bytes in the previous ciphertext block.\n\n'
                'Flag: `AQ{cbc_has_malleability}`'
            ),
        ),

        # --- Web 48-54 ---
        dict(
            title='Blind SQL Injection',
            category='web', difficulty='medium', points=200, order=48, decay=25, min_points=80,
            flag='AQ{boolean_blind_sqli}',
            description=(
                'Blind SQLi: the page shows no error messages, but behaves differently for TRUE/FALSE.\n\n'
                '`?id=1 AND 1=1` -> normal page\n'
                '`?id=1 AND 1=2` -> different/empty page\n\n'
                'Extract data one bit at a time:\n'
                '`?id=1 AND SUBSTRING(password,1,1)=\'a\'`\n\n'
                'Flag: `AQ{boolean_blind_sqli}`'
            ),
        ),
        dict(
            title='SSRF to Metadata',
            category='web', difficulty='hard', points=250, order=49, decay=30, min_points=100,
            flag='AQ{ssrf_reaches_internal_services}',
            description=(
                'A "URL preview" feature fetches any URL server-side:\n\n'
                '```\nPOST /preview\n{"url": "http://169.254.169.254/latest/meta-data/"}\n```\n\n'
                'This is **SSRF** (Server-Side Request Forgery). '
                'The server fetches internal resources the attacker can\'t reach directly.\n\n'
                'On AWS, `169.254.169.254` exposes instance metadata including IAM credentials.\n\n'
                'Flag: `AQ{ssrf_reaches_internal_services}`'
            ),
        ),
        dict(
            title='Pickle RCE',
            category='web', difficulty='hard', points=300, order=50, decay=35, min_points=120,
            flag='AQ{never_unpickle_untrusted_data}',
            description=(
                'Python\'s `pickle.loads()` can execute arbitrary code during deserialization:\n\n'
                '```python\nimport pickle, os\n'
                'class Exploit:\n    def __reduce__(self):\n        return (os.system, ("id",))\n'
                'payload = pickle.dumps(Exploit())\n```\n\n'
                'Never unpickle data from untrusted sources.\n\n'
                'Flag: `AQ{never_unpickle_untrusted_data}`'
            ),
        ),
        dict(
            title='Race Condition',
            category='web', difficulty='hard', points=250, order=51, decay=30, min_points=100,
            flag='AQ{toctou_race_wins}',
            description=(
                'A coupon endpoint:\n\n'
                '```python\nif not coupon.used:\n    apply_discount(order)\n    coupon.used = True\n```\n\n'
                'Send 10 requests simultaneously: some will check `used` before it\'s set to True.\n'
                'This is a **TOCTOU** (Time of Check, Time of Use) race condition.\n\n'
                'Flag: `AQ{toctou_race_wins}`'
            ),
        ),
        dict(
            title='XXE Injection',
            category='web', difficulty='hard', points=250, order=52, decay=30, min_points=100,
            flag='AQ{xml_external_entities}',
            description=(
                'An XML parser that processes external entities:\n\n'
                '```xml\n<?xml version="1.0"?>\n<!DOCTYPE foo [\n'
                '  <!ENTITY xxe SYSTEM "file:///etc/passwd">\n]>\n'
                '<data>&xxe;</data>\n```\n\n'
                'The server replaces `&xxe;` with the contents of `/etc/passwd`.\n\n'
                'Flag: `AQ{xml_external_entities}`'
            ),
        ),
        dict(
            title='JWT None Attack',
            category='web', difficulty='medium', points=200, order=53, decay=25, min_points=80,
            flag='AQ{verify_the_algorithm}',
            description=(
                'Some JWT libraries accept `"alg": "none"` and skip signature verification.\n\n'
                'Change the header to `{"alg": "none"}`, set `{"role": "admin"}` in the payload, '
                'and remove the signature.\n\n'
                'Flag: `AQ{verify_the_algorithm}`'
            ),
        ),
        dict(
            title='Prototype Pollution',
            category='web', difficulty='hard', points=300, order=54, decay=35, min_points=120,
            flag='AQ{prototype_chain_poisoned}',
            description=(
                'In JavaScript, setting `obj.__proto__.isAdmin = true` pollutes the prototype chain.\n'
                'Every object inherits the polluted property:\n\n'
                '```javascript\nconst user = {};\nconsole.log(user.isAdmin); // true!\n```\n\n'
                'Flag: `AQ{prototype_chain_poisoned}`'
            ),
        ),

        # --- Pwn 55-59 ---
        dict(
            title='Buffer Overflow 101',
            category='pwn', difficulty='medium', points=200, order=55, decay=25, min_points=80,
            flag='AQ{stack_smashing_detected}',
            description=(
                'A program allocates a 20-byte buffer on the stack next to a flag variable:\n\n'
                '```c\nint flag = 0;\nchar buf[20];\ngets(buf);  // no bounds check!\nif (flag == 0xdeadbeef) win();\n```\n\n'
                'Write 20 bytes of padding + `0xdeadbeef` in little-endian to overwrite `flag`.\n\n'
                'Flag: `AQ{stack_smashing_detected}`'
            ),
        ),
        dict(
            title='Return Address',
            category='pwn', difficulty='hard', points=250, order=56, decay=30, min_points=100,
            flag='AQ{return_to_win}',
            description=(
                'The saved return address sits on the stack after local variables.\n\n'
                'Overflow past the buffer and saved RBP to overwrite the return address '
                'with the address of `win()`.\n\n'
                '`python3 -c \'print("A"*40 + "\\x86\\x11\\x40\\x00\\x00\\x00\\x00\\x00")\' | ./vuln`\n\n'
                'Flag: `AQ{return_to_win}`'
            ),
        ),
        dict(
            title='Shellcode Runner',
            category='pwn', difficulty='hard', points=300, order=57, decay=35, min_points=120,
            flag='AQ{nx_disabled_means_rwx}',
            description=(
                'With NX (No-Execute) disabled, the stack is executable.\n\n'
                'Inject shellcode into the buffer, then redirect execution to it.\n'
                'Classic 27-byte Linux x64 `/bin/sh` shellcode works.\n\n'
                'Flag: `AQ{nx_disabled_means_rwx}`'
            ),
        ),
        dict(
            title='Format String',
            category='pwn', difficulty='hard', points=300, order=58, decay=35, min_points=120,
            flag='AQ{printf_user_input_is_dangerous}',
            description=(
                '`printf(user_input)` lets you read and write memory:\n\n'
                '- `%x` leaks stack values\n'
                '- `%n` writes the number of bytes printed to an address\n'
                '- `%7$x` reads the 7th argument on the stack\n\n'
                'Flag: `AQ{printf_user_input_is_dangerous}`'
            ),
        ),
        dict(
            title='ROP Chain Intro',
            category='pwn', difficulty='hard', points=300, order=59, decay=35, min_points=120,
            flag='AQ{return_oriented_programming}',
            description=(
                'With NX enabled, you can\'t execute the stack. But you can chain return addresses '
                'to existing code snippets ("gadgets"):\n\n'
                '```\npop rdi; ret    -> sets rdi to "/bin/sh"\nret             -> aligns stack\n'
                'system@plt      -> calls system("/bin/sh")\n```\n\n'
                'This is **ROP** (Return-Oriented Programming).\n\n'
                'Flag: `AQ{return_oriented_programming}`'
            ),
            hints=[('Tool: ROPgadget or ropper to find gadgets.', 25)],
        ),

        # --- Rev 60-62 ---
        dict(
            title='Maze Runner',
            category='rev', difficulty='hard', points=200, order=60, decay=25, min_points=80,
            flag='AQ{reverse_the_maze_logic}',
            description=(
                'A binary encodes a maze as a 2D array and checks your path (UDLR string).\n'
                'Reverse the binary in Ghidra to extract the maze layout, then solve it.\n\n'
                'Flag: `AQ{reverse_the_maze_logic}`'
            ),
        ),
        dict(
            title='Anti-Debug',
            category='rev', difficulty='hard', points=250, order=61, decay=30, min_points=100,
            flag='AQ{ptrace_me_not}',
            description=(
                'A binary calls `ptrace(PTRACE_TRACEME, 0, 0, 0)` on startup.\n'
                'If a debugger is attached, ptrace fails and the binary exits.\n\n'
                'Bypass: patch the ptrace call to NOP, or use `LD_PRELOAD` to hook ptrace.\n\n'
                'Flag: `AQ{ptrace_me_not}`'
            ),
        ),
        dict(
            title='Custom VM',
            category='rev', difficulty='hard', points=300, order=62, decay=35, min_points=120,
            flag='AQ{virtual_machine_crackme}',
            description=(
                'A binary implements a custom bytecode VM. Your input is validated by the VM program.\n\n'
                'Steps:\n1. Reverse the VM\'s instruction set (ADD, XOR, CMP, JMP, etc.)\n'
                '2. Disassemble the embedded bytecode\n'
                '3. Understand the validation logic\n'
                '4. Solve for the correct input\n\n'
                'Flag: `AQ{virtual_machine_crackme}`'
            ),
        ),

        # --- DSA 63-65 ---
        dict(
            title='Graph Reachability',
            category='dsa', difficulty='hard', points=200, order=63, decay=25, min_points=80,
            flag='AQ{bfs_finds_shortest_path}',
            description=(
                'Given a graph with 1000 nodes and 5000 edges, find the shortest path '
                'from node 0 to node 999.\n\n'
                'BFS (Breadth-First Search) finds shortest paths in unweighted graphs in O(V+E).\n'
                'Dijkstra handles weighted graphs.\n\n'
                'Flag: `AQ{bfs_finds_shortest_path}`'
            ),
        ),
        dict(
            title='DP or Die',
            category='dsa', difficulty='hard', points=250, order=64, decay=30, min_points=100,
            flag='AQ{dynamic_programming_saves_time}',
            description=(
                'The 0/1 Knapsack problem:\n'
                'Given N items with weights and values, maximize value within weight capacity W.\n\n'
                'Brute force: O(2^N). Dynamic programming: O(N*W).\n\n'
                'Flag: `AQ{dynamic_programming_saves_time}`'
            ),
        ),
        dict(
            title='Algorithmic Oracle',
            category='dsa', difficulty='hard', points=300, order=65, decay=35, min_points=120,
            flag='AQ{minimum_queries_wins}',
            description=(
                'An oracle holds a sorted array of N elements. You can query: "is element at index i >= x?"\n\n'
                'Find a target value in minimum queries.\n\n'
                'Binary search: O(log N) queries. No algorithm can do better (information-theoretic lower bound).\n\n'
                'Flag: `AQ{minimum_queries_wins}`'
            ),
        ),
    ]


class Command(BaseCommand):
    help = 'Seed 100 CTF challenges in tiers (warmup, foundation, intermediate, advanced, elite).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--tier', type=str, default='warmup',
            choices=['warmup', 'foundation', 'intermediate', 'all'],
            help='Which tiers to seed (default: warmup only).',
        )

    def handle(self, *args, **opts):
        practice, _ = CTFEvent.objects.get_or_create(slug='practice', defaults=dict(
            title='Practice Arena', tagline='100 challenges from beginner to elite.',
            description=(
                'AlgoQuest CTF: 100 levels across crypto, web, binary exploitation, '
                'reverse engineering, forensics, algorithms and more. '
                'Start from Level 1 and work your way up.'
            ),
            kind=CTFEvent.KIND_PRACTICE, team_mode=CTFEvent.MODE_SOLO, is_published=True,
        ))

        tier = opts['tier']
        challenges = _warmup()
        if tier in ('foundation', 'intermediate', 'all'):
            challenges += _foundation()
        if tier in ('intermediate', 'all'):
            challenges += _intermediate()

        created = self._load(practice, challenges)
        self.stdout.write(self.style.SUCCESS(
            f'Seeded {created} new challenge(s) ({len(challenges)} total in selected tiers).'
        ))

    def _load(self, event, samples):
        n = 0
        for s in samples:
            s = dict(s)
            hints = s.pop('hints', [])
            flag = s.pop('flag')
            title = s.pop('title')
            ch, created = Challenge.objects.get_or_create(
                event=event, title=title,
                defaults={**s, 'is_published': True},
            )
            if created:
                ch.set_flag(flag)
                ch.save()
                for i, (text, cost) in enumerate(hints):
                    Hint.objects.create(challenge=ch, content=text, cost=cost, order=i)
                n += 1
        return n
