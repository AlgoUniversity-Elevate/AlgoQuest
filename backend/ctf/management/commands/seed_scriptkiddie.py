# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Seed original Script Kiddie tier wargame challenges for AlgoQuest."""

from django.conf import settings
from django.core.management.base import BaseCommand
from ctf.models import CTFEvent, Challenge


# Series slug -> (username prefix, port, protocol).
# The host comes from settings.ARPANET_HOST at runtime.
SERIES_PORT_MAP = {
    'Terminal Quest': ('arpanet',  2220, 'ssh'),
    'Web Siege':      ('websiege', 8080, 'http'),
    'Shadow Walk':    ('shadow',   2223, 'ssh'),
    'Cipher Forge':   ('cipher',   2231, 'ssh'),
    'Stack Smasher':  ('smasher',  2226, 'ssh'),
    'Blind Strike':   ('blind',    2221, 'ssh'),
    'Deep Dive':      ('deep',     2227, 'ssh'),
    'Heap Wars':      ('heap',     2225, 'ssh'),
    'Net Storm':      ('netstorm', 2228, 'ssh'),
    'Page Turner':    ('pturner',  2224, 'ssh'),
    'Mixed Signals':  ('mixed',    2230, 'ssh'),
    'Speed Demon':    ('speedd',   2232, 'ssh'),
}


def _connection_info(series, level):
    """Build the SSH/HTTP connection string for a wargame level."""
    mapping = SERIES_PORT_MAP.get(series)
    if not mapping:
        return ''
    prefix, port, proto = mapping
    host = getattr(settings, 'ARPANET_HOST', 'localhost')
    if proto == 'http':
        return f'http://{host}:{port}'
    return f'ssh {prefix}{level}@{host} -p {port}'


# 12 original wargame series with Level 0 -> Level N naming

WARGAMES = [
    # 1. TERMINAL QUEST (34 levels, 0-33)
    {
        'series': 'Terminal Quest',
        'category': 'misc',
        'levels': {
            0: ('easy', 25, 'SSH into the challenge server using the credentials provided. Find the flag in the welcome message.'),
            1: ('easy', 25, 'A file named readme sits in your home directory. Read it.'),
            2: ('easy', 30, 'The flag is in a file whose name contains spaces. Figure out how to open it.'),
            3: ('easy', 30, 'Someone hid a file. It starts with a dot. Find it.'),
            4: ('easy', 40, 'Ten files in a directory. Only one is human-readable text. Which one?'),
            5: ('easy', 40, 'Find the file that is exactly 1033 bytes.'),
            6: ('easy', 50, 'A file is owned by a specific user and group. Find it using the right flags on find.'),
            7: ('easy', 50, 'The flag is next to the word "AlgoQuest" somewhere inside a large file. Grep it.'),
            8: ('easy', 50, 'A file has many duplicate lines. The flag is the only unique one.'),
            9: ('easy', 60, 'The flag is base64-encoded inside data.txt.'),
            10: ('medium', 60, 'The flag has been ROT13 encoded. Reverse it.'),
            11: ('medium', 70, 'The flag is a hex dump. Convert it back to text.'),
            12: ('medium', 70, 'A file has been compressed multiple times with different tools. Unwrap all layers.'),
            13: ('medium', 80, 'An SSH private key is stored in a file. Use it to log into the next level.'),
            14: ('medium', 80, 'Submit the current password to a port on localhost to get the next one.'),
            15: ('medium', 90, 'Connect over SSL/TLS to a service running on a local port.'),
            16: ('medium', 100, 'Scan local ports 31000-32000. One speaks SSL. Find it and submit the password.'),
            17: ('medium', 80, 'Two files are almost identical. The changed line contains the flag.'),
            18: ('medium', 100, 'Your .bashrc logs you out immediately. Find a way to bypass it.'),
            19: ('medium', 100, 'A setuid binary can read any file. Use it to read the flag.'),
            20: ('hard', 120, 'A setuid binary accepts a 4-digit PIN. Script the brute force.'),
            21: ('hard', 120, 'A cron job writes the password somewhere every minute. Find where.'),
            22: ('hard', 130, 'A cron job runs a script. Read the script, figure out where it hides the output.'),
            23: ('hard', 140, 'A cron job executes your code. Write a script it will run to leak the flag.'),
            24: ('hard', 150, 'A daemon checks a 4-digit pin via a script. Brute force it over the network.'),
            25: ('hard', 160, 'A setuid binary does something complex. Use GDB or write shellcode to extract the flag.'),
            26: ('hard', 160, 'You are in a restricted shell. Escape it.'),
            27: ('hard', 120, 'The flag is hidden somewhere in a git repository. Check the logs.'),
            28: ('hard', 130, 'The flag is on a different branch. Explore the repo.'),
            29: ('hard', 140, 'The flag was in a commit that was later overwritten. Find it in the reflog.'),
            30: ('hard', 160, 'A remote git repo has a post-receive hook. Push the right content to trigger it.'),
            31: ('hard', 170, 'The git pre-push hook runs a validator. Exploit it.'),
            32: ('hard', 180, 'Another restricted shell. This one filters more. Find the bypass.'),
            33: ('hard', 200, 'Final terminal challenge. Combine everything you have learned.'),
        },
    },

    # 2. WEB SIEGE (34 levels, 0-33)
    {
        'series': 'Web Siege',
        'category': 'web',
        'levels': {
            0: ('easy', 25, 'The flag is hidden in the HTML source code. Right-click and inspect.'),
            1: ('easy', 25, 'Right-click is disabled via JavaScript. Find another way to view the source.'),
            2: ('easy', 30, 'Directory listing is enabled. Browse to find a hidden file.'),
            3: ('easy', 30, 'Check robots.txt for disallowed paths. One contains the flag.'),
            4: ('easy', 40, 'The page only shows the flag if you come from a specific referrer.'),
            5: ('easy', 40, 'Change your cookie from guest to admin.'),
            6: ('easy', 50, 'The source includes a secret file. Figure out the path and read it.'),
            7: ('easy', 50, 'A form passes user input directly to a shell command. Inject your way in.'),
            8: ('medium', 60, 'The source shows the encoding algorithm. Reverse it to find the password.'),
            9: ('medium', 60, 'Input is filtered by a regex. Find a payload that slips through.'),
            10: ('medium', 70, 'The page checks your User-Agent string. Send the right one.'),
            11: ('medium', 80, 'The admin cookie is XOR-encrypted. The algorithm is in the source. Decrypt it.'),
            12: ('medium', 80, 'Upload an image with PHP code in the EXIF comment field.'),
            13: ('medium', 90, 'Make the server request an internal endpoint on your behalf (SSRF).'),
            14: ('medium', 100, 'The login form is vulnerable to SQL injection. Get in as admin.'),
            15: ('medium', 110, 'You cannot see the SQL output. Use boolean-based blind injection.'),
            16: ('hard', 120, 'Command injection, but many characters are blacklisted. Find what is left.'),
            17: ('hard', 120, 'SQL injection works but the page only shows one row. Extract the rest.'),
            18: ('hard', 130, 'Session IDs are sequential. Predict the admin session.'),
            19: ('hard', 130, 'The session token is based on a weak random seed. Reverse-engineer it.'),
            20: ('hard', 140, 'Inject content into session files via a controllable path.'),
            21: ('hard', 140, 'Two apps share session storage. Exploit the overlap.'),
            22: ('hard', 150, 'A redirect hides the real response. Catch it before it disappears.'),
            23: ('hard', 150, 'PHP loose comparison lets you bypass authentication with the right type.'),
            24: ('hard', 160, 'strcmp() behaves differently when given an array instead of a string.'),
            25: ('hard', 160, 'A logging function includes user-controlled paths. Exploit it.'),
            26: ('hard', 170, 'Upload a serialized object that writes a file when deserialized.'),
            27: ('hard', 170, 'SQL injection, but the query returns exactly one row. Work around it.'),
            28: ('hard', 180, 'A query parameter is encrypted. Manipulate the ciphertext.'),
            29: ('hard', 180, 'The backend uses CGI. Inject parameters via creative input.'),
            30: ('hard', 190, 'Class autoloading from user-controlled input. Load a malicious one.'),
            31: ('hard', 190, 'The upload filter blocks .php. Find an extension that still executes.'),
            32: ('hard', 200, 'Upload an .htaccess to enable PHP execution in the upload directory.'),
            33: ('hard', 250, 'Full exploitation chain combining multiple web techniques.'),
        },
    },

    # 3. SHADOW WALK (8 levels, 0-7)
    {
        'series': 'Shadow Walk',
        'category': 'rev',
        'levels': {
            0: ('easy', 50, 'Search through hidden config files in your home directory for the password.'),
            1: ('easy', 60, 'A binary checks a password. Use ltrace to see the comparison.'),
            2: ('medium', 80, 'A setuid binary follows symlinks. Create one pointing to the flag file.'),
            3: ('medium', 90, 'The binary compares input to a hardcoded value. Reverse it.'),
            4: ('medium', 100, 'A binary reads from a hidden file descriptor. Find it in /proc.'),
            5: ('medium', 110, 'The binary checks if a file contains specific content. Create that file.'),
            6: ('hard', 130, 'The binary requires specific arguments in a specific order. Figure them out.'),
            7: ('hard', 150, 'Final binary challenge. No hints. Reverse and exploit.'),
        },
    },

    # 4. CIPHER FORGE (8 levels, 0-7)
    {
        'series': 'Cipher Forge',
        'category': 'crypto',
        'levels': {
            0: ('easy', 50, 'The password is Base64 encoded. Decode it.'),
            1: ('easy', 50, 'A message shifted by 13 positions. ROT13 it back.'),
            2: ('easy', 70, 'Caesar cipher with an unknown shift value. Try all 25.'),
            3: ('medium', 90, 'A substitution cipher. Use letter frequency analysis to break it.'),
            4: ('medium', 110, 'Vigenere cipher. The key is short. Find the key length first.'),
            5: ('medium', 130, 'Longer key this time. Apply Kasiski examination.'),
            6: ('hard', 150, 'A stream cipher uses a weak PRNG. Predict the keystream.'),
            7: ('hard', 180, 'Final crypto challenge. Multiple layers of classical ciphers.'),
        },
    },

    # 5. STACK SMASHER (10 levels, 0-9)
    {
        'series': 'Stack Smasher',
        'category': 'pwn',
        'levels': {
            0: ('easy', 75, 'Overflow a buffer to change the value of a stack variable.'),
            1: ('easy', 85, 'No NX. Inject shellcode onto the stack and jump to it.'),
            2: ('medium', 100, 'Store your shellcode in an environment variable. Overflow to jump there.'),
            3: ('medium', 110, 'Limited buffer space. Build a compact exploit.'),
            4: ('medium', 120, 'Overflow to call a chain of functions in the right order.'),
            5: ('medium', 130, 'A format string vulnerability. Leak memory, then overwrite.'),
            6: ('hard', 150, 'Overwrite a function pointer via a two-stage overflow.'),
            7: ('hard', 160, 'Use format string writes (%n) to overwrite a target address.'),
            8: ('hard', 180, 'Very small buffer. Creative exploitation required.'),
            9: ('hard', 200, 'Final stack exploitation. Full ASLR, partial RELRO. Pop a shell.'),
        },
    },

    # 6. BLIND STRIKE (8 levels, 0-7)
    {
        'series': 'Blind Strike',
        'category': 'pwn',
        'levels': {
            0: ('easy', 100, 'A binary checks a password. No source. Reverse and bypass the check.'),
            1: ('medium', 120, 'Overflow into the return address. No source code to guide you.'),
            2: ('medium', 130, 'The binary creates files with predictable names. Exploit the pattern.'),
            3: ('medium', 140, 'Find and exploit a format string bug with no source.'),
            4: ('hard', 160, 'The binary uses its PID for file access. Predict it.'),
            5: ('hard', 170, 'A network binary with a file descriptor shuffling trick.'),
            6: ('hard', 180, 'Dropped into a restricted environment. Break free.'),
            7: ('hard', 200, 'Final blind exploitation. No source, no hints.'),
        },
    },

    # 7. DEEP DIVE (9 levels, 0-8)
    {
        'series': 'Deep Dive',
        'category': 'pwn',
        'levels': {
            0: ('medium', 150, 'The password is obfuscated in the binary. Find it without source.'),
            1: ('medium', 160, 'Buffer overflow with no source. More protections this time.'),
            2: ('hard', 180, 'Exploit the binary using knowledge of argv and environment layout.'),
            3: ('hard', 200, 'Your first heap exploitation. Use-after-free with no source.'),
            4: ('hard', 220, 'Two vulnerabilities. Chain them for a shell.'),
            5: ('hard', 240, 'Advanced format string exploitation with restrictions.'),
            6: ('insane', 280, 'Multiple binaries interact. Exploit the chain.'),
            7: ('insane', 320, 'Extremely constrained exploitation. Think outside the box.'),
            8: ('insane', 400, 'Final deep dive. The hardest binary challenge.'),
        },
    },

    # 8. HEAP WARS (10 levels, 0-9)
    {
        'series': 'Heap Wars',
        'category': 'pwn',
        'levels': {
            0: ('medium', 150, 'Basic heap overflow. Overwrite an adjacent chunk header.'),
            1: ('medium', 160, 'Stack is protected. Use a heap-based approach instead.'),
            2: ('hard', 180, 'Full ASLR. Leak an address first, then exploit.'),
            3: ('hard', 200, 'A dangling pointer is reused. Control what it points to.'),
            4: ('hard', 220, 'Build a ROP chain to bypass NX protection.'),
            5: ('hard', 240, 'Trigger a double-free and exploit the allocator.'),
            6: ('insane', 280, 'Shape the heap layout precisely to control allocation.'),
            7: ('insane', 320, 'The binary interacts with kernel data structures. Exploit it.'),
            8: ('insane', 360, 'All protections on. Find the bypass.'),
            9: ('insane', 400, 'Final heap warfare. Full exploitation under all mitigations.'),
        },
    },

    # 9. NET STORM (28 levels, 0-27)
    {
        'series': 'Net Storm',
        'category': 'pwn',
        'levels': {
            0: ('medium', 100, 'Read integers from a network socket and compute the answer.'),
            1: ('medium', 110, 'Basic buffer overflow in a network service.'),
            2: ('medium', 120, 'A setuid binary with a network component.'),
            3: ('medium', 130, 'A DES-based hash. Crack it offline.'),
            4: ('medium', 140, 'Format string vulnerability over the network.'),
            5: ('medium', 150, 'Manipulate hashes to satisfy a server check.'),
            6: ('hard', 160, 'Escape a restricted network environment.'),
            7: ('hard', 170, 'Multi-stage network exploitation.'),
            8: ('hard', 180, 'Advanced binary exploitation via network.'),
            9: ('hard', 190, 'Return-to-libc over a network connection.'),
            10: ('hard', 200, 'Heap exploitation via a network protocol.'),
            11: ('hard', 210, 'Exploit a signal handler race condition.'),
            12: ('hard', 220, 'Race condition between file operations.'),
            13: ('hard', 230, 'Exploit a custom network protocol.'),
            14: ('hard', 240, 'Advanced format string writes over network.'),
            15: ('hard', 250, 'Overwrite the GOT entry of a function.'),
            16: ('insane', 270, 'Pivot the stack to your controlled buffer.'),
            17: ('insane', 290, 'Full RELRO bypass over the network.'),
            18: ('insane', 310, 'Escape a sandboxed network process.'),
            19: ('insane', 330, 'Exploit across different architectures.'),
            20: ('insane', 350, 'Manipulate kernel data structures from userland.'),
            21: ('insane', 370, 'Build an extremely complex ROP chain.'),
            22: ('insane', 390, 'Timing-based exploitation over the network.'),
            23: ('insane', 400, 'Exploit a cryptographic oracle service.'),
            24: ('insane', 420, 'Exploit multiple cooperating processes.'),
            25: ('insane', 440, 'The ultimate heap exploitation over network.'),
            26: ('insane', 480, 'Complete exploitation chain: leak, pivot, shell.'),
            27: ('insane', 500, 'Final network exploitation. Everything combined.'),
        },
    },

    # 10. PAGE TURNER (7 levels, 0-6)
    {
        'series': 'Page Turner',
        'category': 'misc',
        'levels': {
            0: ('easy', 50, 'Use man pages to find the right flag for a command.'),
            1: ('easy', 60, 'Find a specific option described in the manual.'),
            2: ('easy', 70, 'Use man to understand chmod octal notation. Apply it.'),
            3: ('medium', 90, 'The answer is in a different section of the manual. Navigate there.'),
            4: ('medium', 110, 'Read the system call documentation to find a hidden feature.'),
            5: ('hard', 130, 'The man page is incomplete. The full answer is in info pages.'),
            6: ('hard', 150, 'Final documentation challenge. Combine multiple man page sections.'),
        },
    },

    # 11. MIXED SIGNALS (16 levels, 0-15)
    {
        'series': 'Mixed Signals',
        'category': 'misc',
        'levels': {
            0: ('easy', 75, 'The password is stored in an environment variable.'),
            1: ('easy', 75, 'Run strings on a binary to find embedded text.'),
            2: ('easy', 80, 'A program reads from a specific file descriptor. Feed it.'),
            3: ('medium', 90, 'Explore /proc to find information about a running process.'),
            4: ('medium', 100, 'Analyze a network connection to find leaked data.'),
            5: ('medium', 110, 'LD_PRELOAD a custom shared library to hook a function.'),
            6: ('medium', 120, 'Send the right signal to a process at the right time.'),
            7: ('hard', 130, 'Recover deleted data from a filesystem image.'),
            8: ('hard', 140, 'A timing-sensitive challenge. Be precise.'),
            9: ('hard', 150, 'Multiple binaries that pass data between them. Exploit the chain.'),
            10: ('hard', 160, 'Reverse-engineer a custom binary protocol.'),
            11: ('hard', 170, 'Analyze memory-mapped files to find the flag.'),
            12: ('hard', 180, 'Deep Linux knowledge required. Namespaces and cgroups.'),
            13: ('hard', 200, 'Multi-stage challenge combining 3+ techniques.'),
            14: ('hard', 220, 'Everything mixed together. Bring all your skills.'),
            15: ('hard', 250, 'Final mixed challenge. The ultimate test.'),
        },
    },

    # 12. SPEED DEMON (7 levels, 0-6)
    {
        'series': 'Speed Demon',
        'category': 'dsa',
        'levels': {
            0: ('easy', 75, 'Read a file and submit its contents within 5 seconds.'),
            1: ('easy', 80, 'Solve a mathematical computation and respond before the timeout.'),
            2: ('medium', 100, 'Automate a network interaction that must complete in under 3 seconds.'),
            3: ('medium', 120, 'Exploit a vulnerability before the process exits (2 second window).'),
            4: ('hard', 150, 'Win a race condition by acting faster than the program.'),
            5: ('hard', 180, 'A complex timed puzzle requiring both speed and logic.'),
            6: ('hard', 200, 'Final speed challenge. Script everything or lose.'),
        },
    },
]


class Command(BaseCommand):
    help = 'Seed original Script Kiddie tier wargame challenges for AlgoQuest.'

    def add_arguments(self, parser):
        parser.add_argument('--event', default='practice', help='Event slug (default: practice)')
        parser.add_argument('--update', action='store_true',
                            help='Also update connection_info on existing challenges that are missing it.')

    def handle(self, *args, **options):
        slug = options['event']
        update = options['update']
        event = CTFEvent.objects.filter(slug=slug).first()
        if not event:
            self.stderr.write(f'Event "{slug}" not found.')
            return

        created = 0
        skipped = 0
        updated = 0
        order_offset = 1000

        for game in WARGAMES:
            series = game['series']
            category = game['category']
            levels = game['levels']
            self.stdout.write(f'\n--- {series} ({len(levels)} levels) ---')

            for level_num in sorted(levels.keys()):
                difficulty, points, topic = levels[level_num]
                title = f'{series} Level {level_num}'

                if Challenge.objects.filter(event=event, title=title).exists():
                    skipped += 1
                    continue

                series_slug = series.lower().replace(' ', '_')

                description = (
                    f'## {series} - Level {level_num}\n\n'
                    f'**Objective:** {topic}\n\n'
                    f'*Part of the {series} wargame series.*'
                )

                conn = _connection_info(series, level_num)

                ch = Challenge(
                    event=event,
                    title=title,
                    category=category,
                    difficulty=difficulty,
                    description=description,
                    connection_info=conn,
                    tier='script-kiddie',
                    points=points,
                    order=order_offset,
                    is_published=True,
                )
                ch.set_flag(f'AQ{{{series_slug}_level_{level_num}}}')
                ch.save()
                created += 1
                order_offset += 1

        if update:
            self.stdout.write(f'\n--- Updating existing challenges with missing connection info ---')
            for game in WARGAMES:
                series = game['series']
                for level_num in sorted(game['levels'].keys()):
                    title = f'{series} Level {level_num}'
                    conn = _connection_info(series, level_num)
                    if not conn:
                        continue
                    updated_count = Challenge.objects.filter(
                        event=event, title=title, connection_info='',
                    ).update(connection_info=conn)
                    if updated_count:
                        updated += updated_count
                        self.stdout.write(f'  Updated: {title}')

        self.stdout.write(self.style.SUCCESS(
            f'\nDone: {created} created, {skipped} skipped, {updated} updated.'
        ))
