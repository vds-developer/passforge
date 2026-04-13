# PassForge 🔐

A LastPass-style **password generator CLI** written in pure Python. No third-party dependencies — just the standard library.

```
  ____               ___                    
 |  _ \ __ _ ___ ___|  _|  ___  _ __ __ _ ___ 
 | |_) / _` / __/ __| |_  / _ \| '__/ _` |  _|
 |  __| (_| \__ \__ \  _|| (_) | | | (_| |  _|
 |_|   \__,_|___/___/_|   \___/|_|  \__, |_|  
                                     |___/     
```

---

## Features

- **Standard passwords** — configurable length, character classes, and minimums
- **Pronounceable passwords** — phonetic consonant-vowel patterns, easy to read aloud
- **Passphrases** — XKCD/Bitwarden-style word chains with custom separators
- **Entropy analysis** — real-time bit-strength meter and class breakdown
- **Clipboard support** — copies to clipboard on macOS, Linux, and Windows
- **Batch generation** — generate and optionally save N passwords at once
- **Pipe-friendly** — `--quiet` mode for scripting and shell pipelines
- **Zero dependencies** — runs on Python 3.8+ with no `pip install`

---

## Requirements

| Requirement | Details |
|---|---|
| Python | 3.8 or later |
| OS | macOS, Linux, Windows |
| Dependencies | None (standard library only) |

---

## Installation

```bash
# Clone or download the single file
curl -O https://example.com/passforge.py   # or copy manually

# Make it executable (macOS / Linux)
chmod +x passforge.py

# Optional: add to your PATH so you can run it from anywhere
mv passforge.py /usr/local/bin/passforge
```

Then run it:

```bash
python3 passforge.py        # via Python
passforge                   # if on PATH and executable
```

---

## Quick Start

```bash
# A secure 20-character password (default)
python3 passforge.py

# A 32-character password
python3 passforge.py -l 32

# 5 passwords at once
python3 passforge.py -n 5

# XKCD-style passphrase
python3 passforge.py --passphrase --words 5

# Pronounceable password (easy to read/type)
python3 passforge.py --pronounceable -l 20

# Show entropy and strength analysis
python3 passforge.py -l 24 --analyse

# Copy result directly to clipboard
python3 passforge.py --copy
```

---

## All Options

```
usage: passforge [-h] [-l N] [-n N]
                 [--no-uppercase] [--no-lowercase] [--no-digits] [--no-symbols]
                 [--min-upper N] [--min-lower N] [--min-digit N] [--min-symbol N]
                 [--no-ambiguous] [--no-similar] [--exclude CHARS] [--no-repeat]
                 [--custom-symbols CHARS]
                 [--pronounceable] [--passphrase] [--words N] [--separator SEP]
                 [--wordlist FILE]
                 [--analyse] [--copy] [-o FILE] [--no-banner] [-q]
```

### Length & Count

| Flag | Default | Description |
|---|---|---|
| `-l N`, `--length N` | `20` | Password length in characters |
| `-n N`, `--count N` | `1` | Number of passwords to generate |

### Character Classes

| Flag | Description |
|---|---|
| `--no-uppercase` | Exclude A–Z |
| `--no-lowercase` | Exclude a–z |
| `--no-digits` | Exclude 0–9 |
| `--no-symbols` | Exclude `!@#$%^&*` etc. |

At least one class must remain enabled. Default is all four active.

### Minimum Character Counts

These flags guarantee a minimum number of characters from each class appear in the output. Useful when a site requires "at least 2 digits".

| Flag | Default | Description |
|---|---|---|
| `--min-upper N` | `1` | Minimum uppercase letters |
| `--min-lower N` | `1` | Minimum lowercase letters |
| `--min-digit N` | `1` | Minimum digits |
| `--min-symbol N` | `1` | Minimum symbols |

> **Note:** The sum of all minimums must not exceed `--length`.

### Exclusions & Restrictions

| Flag | Description |
|---|---|
| `--no-ambiguous` | Exclude `0 O o I l 1` — characters that look the same at small sizes |
| `--no-similar` | Exclude a broader set: `0 O 8 B 1 I l 5 S 2 Z` |
| `--exclude CHARS` | Exclude a custom set of characters, e.g. `--exclude '{}[]'` |
| `--no-repeat` | No character appears twice in the same password |
| `--custom-symbols CHARS` | Replace the default symbol set with only these characters |

**Default symbol set:** `!@#$%^&*()_+-=[]{}|;':",./<>?`

### Generation Modes

| Flag | Description |
|---|---|
| `--pronounceable` | Alternate consonant–vowel pattern, sprinkled with digits/symbols |
| `--passphrase` | Word-based passphrase (see below) |
| `--words N` | Number of words in passphrase (default: `4`) |
| `--separator SEP` | Separator between words (default: `-`) |
| `--wordlist FILE` | Path to a custom word list (one word per line, min 100 words) |

### Output

| Flag | Description |
|---|---|
| `--analyse` / `--analyze` | Print entropy (bits), pool size, strength label, and char classes |
| `--copy` | Copy the first password to the system clipboard |
| `-o FILE`, `--output FILE` | Save all generated passwords to a text file (one per line) |
| `--no-banner` | Suppress the ASCII art banner |
| `-q`, `--quiet` | Print passwords only — no banner, labels, or analysis |

---

## Generation Modes In Detail

### Standard Mode (default)

Generates a cryptographically random password from a configurable character pool using Python's `secrets.SystemRandom`, which draws from the OS CSPRNG (`/dev/urandom` on Unix, `CryptGenRandom` on Windows).

```bash
python3 passforge.py -l 24 --min-digit 3 --no-ambiguous
```

### Pronounceable Mode

Alternates consonants and vowels to produce passwords that can be read aloud or memorised more easily, while still meeting digit and symbol minimums.

```bash
python3 passforge.py --pronounceable -l 18
# Example output: Xabutefi7_wakiloMe
```

> Pronounceable mode uses a heuristic pattern, not a phoneme dictionary. It improves memorability but does not reduce entropy compared to a same-length random password from the same pool.

### Passphrase Mode

Generates an XKCD-style word chain. Inspired by Bitwarden and the [XKCD #936](https://xkcd.com/936/) comic on password strength.

```bash
python3 passforge.py --passphrase --words 6 --separator '_'
# Example output: Forge_River_Prism_Orbit_Crane_Solar-4291
```

- Words are capitalised when `--no-uppercase` is not set.
- A random number is appended when `--no-digits` is not set.
- Uses a built-in 200-word fallback list, or your own via `--wordlist`.

**Custom word list format** — one word per line, minimum 100 words:
```
apple
arrow
beach
...
```

---

## Entropy & Strength

When `--analyse` is passed, PassForge calculates Shannon entropy as:

```
entropy = length × log₂(pool_size)
```

| Entropy | Strength Label |
|---|---|
| < 28 bits | Very Weak |
| 28 – 49 bits | Weak |
| 50 – 71 bits | Fair |
| 72 – 95 bits | Strong |
| 96+ bits | Very Strong |

**Example output:**

```
  ── Analysis ──────────────────────────────
  Length  : 32
  Pool    : 62 unique characters
  Entropy : [██████████████████████████████] Very Strong (190.5 bits)
  Classes : UPPER, lower, d1g1ts
```

---

## Scripting & Automation

### Pipe to another command

```bash
# Use the generated password as input to another tool
python3 passforge.py -q | xargs echo "Your password is:"

# Feed into a variable in bash
PW=$(python3 passforge.py -q)
echo "Generated: $PW"
```

### Generate and save a batch

```bash
python3 passforge.py -q -n 50 -o bulk.txt
```

### Cron / scheduled regeneration

```bash
# Add to crontab to refresh a password file weekly
0 9 * * 1 python3 /usr/local/bin/passforge.py -q -l 32 > /etc/myapp/secret.key
```

### Shell alias

Add to your `~/.bashrc` or `~/.zshrc`:

```bash
alias pw='python3 /path/to/passforge.py --copy --no-banner'
alias pwp='python3 /path/to/passforge.py --passphrase --copy --no-banner'
```

---

## Clipboard Support

The `--copy` flag copies the first generated password to the system clipboard. It tries the following tools in order:

| Platform | Tool Used |
|---|---|
| macOS | `pbcopy` (built-in) |
| Linux (X11) | `xclip` → `xsel` → `wl-copy` |
| Linux (Wayland) | `wl-copy` |
| Windows | `clip` (built-in) |

If no clipboard tool is found, a warning is printed and the password is still shown in the terminal.

---

## Security Notes

- All randomness comes from `secrets.SystemRandom`, which uses the OS cryptographic random source. It is suitable for generating passwords and security tokens.
- Passwords are never logged, written to temp files, or sent over a network.
- When using `--output`, the file is written in plaintext. Protect it accordingly (e.g. `chmod 600 passwords.txt`).
- The built-in word list contains ~200 common words. For maximum passphrase entropy, supply a larger list (e.g. the EFF long word list with 7,776 words) via `--wordlist`.

---

## Examples Cheatsheet

```bash
# Defaults — 20 chars, all classes
python3 passforge.py

# Strong, no ambiguous chars, clipboard
python3 passforge.py -l 32 --no-ambiguous --copy

# PIN-style (digits only)
python3 passforge.py -l 6 --no-uppercase --no-lowercase --no-symbols

# Letters + digits only (no symbols)
python3 passforge.py -l 16 --no-symbols

# Strict policy: 3 digits, 2 symbols, 24 chars
python3 passforge.py -l 24 --min-digit 3 --min-symbol 2

# Passphrase, underscore separator, 5 words
python3 passforge.py --passphrase --words 5 --separator '_'

# Passphrase with your own word list
python3 passforge.py --passphrase --wordlist ~/eff_large_wordlist.txt --words 6

# Pronounceable, no symbols (for typing on mobile)
python3 passforge.py --pronounceable -l 16 --no-symbols

# Batch: 20 passwords, save to file, quiet
python3 passforge.py -n 20 -o out.txt -q

# Analyse only (no clipboard, no save)
python3 passforge.py -l 28 --analyse --no-banner

# Pipe-friendly one-liner
python3 passforge.py -q -l 40 --no-symbols
```

---

## Code Structure

```
passforge.py
├── C                     # ANSI colour codes
├── supports_color()      # TTY detection
├── c()                   # Colour formatter
│
├── Profile               # Dataclass: all generator settings
│
├── charset_size()        # Unique characters in pool
├── entropy_bits()        # Shannon entropy calculation
├── strength_label()      # Map bits → label + colour
│
├── AMBIGUOUS / SIMILAR   # Character exclusion sets
├── DEFAULT_SYM           # Default symbol pool
├── build_pool()          # Assemble character pool from Profile
│
├── make_pronounceable()  # Phonetic password generator
├── load_wordlist()       # Load word list (file or built-in)
├── make_passphrase()     # Word-chain passphrase generator
│
├── generate_password()   # Core dispatcher (routes to mode)
├── generate_multiple()   # Batch wrapper
│
├── strength_bar()        # Visual entropy bar
├── copy_to_clipboard()   # Cross-platform clipboard helper
├── save_to_file()        # Write passwords to disk
│
├── print_banner()        # ASCII art header
├── print_password()      # Single password output line
├── print_analysis()      # Entropy + class breakdown display
│
├── build_parser()        # argparse configuration
└── main()                # Entry point
```

---

## License

MIT — use freely, modify, redistribute.
