#!/usr/bin/env python3
"""
PassForge — A LastPass-style Password Generator CLI
"""

import argparse
import math
import random
import re
import secrets
import string
import sys
from dataclasses import dataclass, field
from typing import Optional


# ── ANSI color helpers ────────────────────────────────────────────────────────

class C:
    RESET  = "\033[0m"
    BOLD   = "\033[1m"
    DIM    = "\033[2m"
    RED    = "\033[91m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    MAGENTA= "\033[95m"
    CYAN   = "\033[96m"
    WHITE  = "\033[97m"
    BG_DARK= "\033[40m"

def supports_color() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

USE_COLOR = supports_color()

def c(text: str, *codes: str) -> str:
    if not USE_COLOR:
        return text
    return "".join(codes) + text + C.RESET


# ── Password profile ───────────────────────────────────────────────────────────

@dataclass
class Profile:
    length: int          = 20
    uppercase: bool      = True
    lowercase: bool      = True
    digits: bool         = True
    symbols: bool        = True
    exclude_ambiguous: bool = False   # 0 O o I l 1
    exclude_similar: bool   = False   # chars that look alike across fonts
    custom_symbols: str  = ""         # override default symbol set
    exclude_chars: str   = ""
    min_upper: int       = 1
    min_lower: int       = 1
    min_digit: int       = 1
    min_symbol: int      = 1
    count: int           = 1
    pronounceable: bool  = False
    passphrase: bool     = False
    words: int           = 4
    separator: str       = "-"
    wordlist: Optional[str] = None    # path to custom word list
    no_repeat: bool      = False


# ── Entropy / strength ────────────────────────────────────────────────────────

def charset_size(profile: Profile) -> int:
    pool = build_pool(profile)
    return len(set(pool))

def entropy_bits(profile: Profile) -> float:
    size = charset_size(profile)
    if size == 0:
        return 0.0
    return profile.length * math.log2(size)

def strength_label(bits: float) -> tuple[str, str]:
    """Return (label, color_code)."""
    if bits < 28:
        return "Very Weak",  C.RED
    if bits < 50:
        return "Weak",       C.RED
    if bits < 72:
        return "Fair",       C.YELLOW
    if bits < 96:
        return "Strong",     C.GREEN
    return     "Very Strong",C.CYAN


# ── Pool / character set ──────────────────────────────────────────────────────

AMBIGUOUS  = "0Oo1Ill"
SIMILAR    = "0O8B1Ill5S2Z"
DEFAULT_SYM = "!@#$%^&*()_+-=[]{}|;':\",./<>?"

def build_pool(profile: Profile) -> str:
    pool = ""
    if profile.lowercase:
        pool += string.ascii_lowercase
    if profile.uppercase:
        pool += string.ascii_uppercase
    if profile.digits:
        pool += string.digits
    if profile.symbols:
        pool += profile.custom_symbols or DEFAULT_SYM

    if profile.exclude_ambiguous:
        pool = "".join(ch for ch in pool if ch not in AMBIGUOUS)
    if profile.exclude_similar:
        pool = "".join(ch for ch in pool if ch not in SIMILAR)
    if profile.exclude_chars:
        pool = "".join(ch for ch in pool if ch not in profile.exclude_chars)

    return pool


# ── Pronounceable password ────────────────────────────────────────────────────

VOWELS     = "aeiou"
CONSONANTS = "bcdfghjklmnpqrstvwxyz"

def make_pronounceable(profile: Profile) -> str:
    """
    Alternate consonant-vowel pairs, sprinkle digits/symbols per the profile.
    Not truly phonetic, but highly memorable.
    """
    rng = secrets.SystemRandom()
    password = []
    toggle = True  # start with consonant
    core_len = profile.length

    # Reserve slots for mandatory chars
    mandatory = []
    if profile.digits and profile.min_digit:
        for _ in range(profile.min_digit):
            mandatory.append(rng.choice(string.digits))
            core_len -= 1
    if profile.symbols and profile.min_symbol:
        syms = profile.custom_symbols or DEFAULT_SYM
        for _ in range(profile.min_symbol):
            mandatory.append(rng.choice(syms))
            core_len -= 1

    for _ in range(max(core_len, 4)):
        if toggle:
            password.append(rng.choice(CONSONANTS))
        else:
            password.append(rng.choice(VOWELS))
        toggle = not toggle

    if profile.uppercase:
        # Capitalise a random letter
        idx = rng.randrange(len(password))
        password[idx] = password[idx].upper()

    password.extend(mandatory)
    rng.shuffle(password)
    return "".join(password[: profile.length])


# ── Passphrase ────────────────────────────────────────────────────────────────

def load_wordlist(path: Optional[str]) -> list[str]:
    if path:
        try:
            with open(path) as f:
                words = [ln.strip() for ln in f if ln.strip()]
            if len(words) >= 100:
                return words
        except OSError as e:
            print(c(f"  Warning: could not open wordlist '{path}': {e}", C.YELLOW))
    # Minimal built-in fallback (~200 words)
    RAW = (
        "apple arrow beach blade brave bronze castle chain cheap cloud coral "
        "crane crisp crown dance daring dawn delta depth drift eagle earth "
        "ember ember empty epoch faith falcon fancy feast field flame flash "
        "fleet flint flood flora flute focal forge frost globe grace grain "
        "grand grant grass grave great green grove guard guide guild habit "
        "haven heart hedge hinge honor horse house hover human humor hyper "
        "ideal image index indie infer inlet inner input ivory joker joint "
        "judge karma knack knife labor lance laser layer light limit linen "
        "lingo lumen lunar magic maple march match medal merit metal might "
        "minor mirage mirth modal model month motor mount mural music naive "
        "nerve night noble noise north noted nylon oasis ocean offer onyx "
        "opera orbit order oxide ozone pager panel paper patch pause peach "
        "pearl pedal phase pilot pixel plain plane plant plaza pluck plume "
        "point polar poppy power press pride prime prism prize probe prose "
        "proud proxy pulse quest queue quota quote radar radio raise rally "
        "rapid ratio reach realm rebel recon relay relic reply resin rider "
        "ridge rifle right rivet river robot rocky route ruler rural rustic "
        "salvo sauce scout sense serum shade shaft shark shift shine short "
        "sigma skill slate smart smash smoke solar solve sonic space spark "
        "speak spear speed spire spoke squad staff stage stake stamp stand "
        "stark start state steel stern storm story strap straw strip study "
        "style sugar super surge swamp swift sword table talon tango taper "
        "thorn tight timer titan token tonic topic torch total touch tower "
        "trace track trade trail train trait tread trend trial tribe troop "
        "trove truly trust turbo ultra umbra unity until upper urban usher "
        "valor value valve vapor vault verse video vigil viral virus vista "
        "vital vivid voice voter watch water wedge wheel while white windy "
        "witty world worth yacht yield young zonal"
    )
    return RAW.split()

def make_passphrase(profile: Profile) -> str:
    words = load_wordlist(profile.wordlist)
    rng = secrets.SystemRandom()
    chosen = [rng.choice(words) for _ in range(profile.words)]
    if profile.uppercase:
        chosen = [w.capitalize() for w in chosen]
    phrase = profile.separator.join(chosen)
    if profile.digits:
        phrase += profile.separator + str(rng.randint(10, 9999))
    return phrase


# ── Core generator ────────────────────────────────────────────────────────────

def generate_password(profile: Profile) -> str:
    if profile.passphrase:
        return make_passphrase(profile)
    if profile.pronounceable:
        return make_pronounceable(profile)

    pool = build_pool(profile)
    if not pool:
        raise ValueError("Character pool is empty — enable at least one character class.")

    rng = secrets.SystemRandom()

    # Build mandatory characters
    mandatory: list[str] = []
    if profile.uppercase and profile.min_upper:
        uc_pool = "".join(ch for ch in pool if ch in string.ascii_uppercase)
        if uc_pool:
            mandatory += [rng.choice(uc_pool) for _ in range(profile.min_upper)]
    if profile.lowercase and profile.min_lower:
        lc_pool = "".join(ch for ch in pool if ch in string.ascii_lowercase)
        if lc_pool:
            mandatory += [rng.choice(lc_pool) for _ in range(profile.min_lower)]
    if profile.digits and profile.min_digit:
        d_pool = "".join(ch for ch in pool if ch in string.digits)
        if d_pool:
            mandatory += [rng.choice(d_pool) for _ in range(profile.min_digit)]
    if profile.symbols and profile.min_symbol:
        s_pool = "".join(
            ch for ch in pool
            if ch not in string.ascii_letters and ch not in string.digits
        )
        if s_pool:
            mandatory += [rng.choice(s_pool) for _ in range(profile.min_symbol)]

    if len(mandatory) > profile.length:
        raise ValueError(
            f"Minimum character requirements ({len(mandatory)}) exceed password length ({profile.length})."
        )

    remainder = profile.length - len(mandatory)
    if profile.no_repeat:
        available = [ch for ch in pool if ch not in mandatory]
        if remainder > len(available):
            raise ValueError(
                f"Cannot generate a {profile.length}-char password with no repeated chars "
                f"from a pool of {len(pool)} (after mandatory slots)."
            )
        fill = rng.sample(available, remainder)
    else:
        fill = [rng.choice(pool) for _ in range(remainder)]

    combined = mandatory + fill
    rng.shuffle(combined)
    return "".join(combined)


def generate_multiple(profile: Profile) -> list[str]:
    return [generate_password(profile) for _ in range(profile.count)]


# ── Strength meter display ────────────────────────────────────────────────────

def strength_bar(bits: float, width: int = 30) -> str:
    label, color = strength_label(bits)
    filled = min(int((bits / 128) * width), width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{c(bar, color)}] {c(label, color, C.BOLD)} ({bits:.1f} bits)"


# ── Clipboard ─────────────────────────────────────────────────────────────────

def copy_to_clipboard(text: str) -> bool:
    try:
        import subprocess
        if sys.platform == "darwin":
            subprocess.run(["pbcopy"], input=text.encode(), check=True)
            return True
        if sys.platform.startswith("linux"):
            for cmd in (["xclip", "-selection", "clipboard"],
                        ["xsel", "--clipboard", "--input"],
                        ["wl-copy"]):
                try:
                    subprocess.run(cmd, input=text.encode(), check=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return True
                except (FileNotFoundError, subprocess.CalledProcessError):
                    continue
        if sys.platform == "win32":
            subprocess.run(["clip"], input=text.encode("utf-16"), check=True)
            return True
    except Exception:
        pass
    return False


# ── Batch / file output ───────────────────────────────────────────────────────

def save_to_file(passwords: list[str], path: str) -> None:
    with open(path, "w") as f:
        for pw in passwords:
            f.write(pw + "\n")
    print(c(f"  ✔ Saved {len(passwords)} password(s) to {path}", C.GREEN))


# ── Pretty printer ────────────────────────────────────────────────────────────

LOGO = r"""
  ____               ___                    
 |  _ \ __ _ ___ ___|  _|  ___  _ __ __ _ ___ 
 | |_) / _` / __/ __| |_  / _ \| '__/ _` |  _|
 |  __| (_| \__ \__ \  _|| (_) | | | (_| |  _|
 |_|   \__,_|___/___/_|   \___/|_|  \__, |_|  
                                     |___/     
"""

def print_banner() -> None:
    if USE_COLOR:
        print(c(LOGO, C.CYAN, C.BOLD))
        print(c("  A LastPass-style Password Generator", C.DIM))
        print()

def print_password(pw: str, idx: int, total: int, profile: Profile) -> None:
    prefix = f"  [{idx+1}/{total}] " if total > 1 else "  "
    pw_display = c(pw, C.WHITE, C.BOLD) if USE_COLOR else pw
    print(f"{prefix}{pw_display}")

def print_analysis(pw: str, profile: Profile) -> None:
    bits = entropy_bits(profile)
    print()
    print(c("  ── Analysis ──────────────────────────────", C.DIM))
    print(f"  Length  : {c(str(len(pw)), C.CYAN)}")
    print(f"  Pool    : {c(str(charset_size(profile)), C.CYAN)} unique characters")
    print(f"  Entropy : {strength_bar(bits)}")

    # Char class breakdown
    classes = []
    if any(ch in string.ascii_uppercase for ch in pw): classes.append("UPPER")
    if any(ch in string.ascii_lowercase for ch in pw): classes.append("lower")
    if any(ch in string.digits          for ch in pw): classes.append("d1g1ts")
    if any(ch not in string.ascii_letters + string.digits for ch in pw): classes.append("Symb@ls")
    print(f"  Classes : {c(', '.join(classes), C.MAGENTA)}")
    print()


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="passforge",
        description="PassForge — A LastPass-style password generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  passforge                           # 20-char password, all classes
  passforge -l 32                     # 32-char password
  passforge -l 16 --no-symbols        # letters + digits only
  passforge -n 5                      # generate 5 passwords
  passforge --pronounceable           # memorable phonetic password
  passforge --passphrase --words 5    # 5-word passphrase (like Bitwarden)
  passforge -l 24 --no-ambiguous      # exclude 0, O, o, I, l, 1
  passforge -l 20 --copy              # copy first result to clipboard
  passforge -l 20 --analyse           # show entropy & strength meter
  passforge -n 10 -o passwords.txt    # save 10 passwords to file
  passforge --custom-symbols '!@#'    # use only these symbols
  passforge -l 16 --no-repeat         # no repeated characters
        """,
    )

    # ── Length & count ────────────────────────────────────────────────────────
    p.add_argument("-l", "--length",  type=int, default=20,
                   metavar="N", help="Password length (default: 20)")
    p.add_argument("-n", "--count",   type=int, default=1,
                   metavar="N", help="Number of passwords to generate (default: 1)")

    # ── Character classes ─────────────────────────────────────────────────────
    cls = p.add_argument_group("Character classes")
    cls.add_argument("--no-uppercase", dest="uppercase", action="store_false",
                     help="Exclude uppercase letters")
    cls.add_argument("--no-lowercase", dest="lowercase", action="store_false",
                     help="Exclude lowercase letters")
    cls.add_argument("--no-digits",    dest="digits",    action="store_false",
                     help="Exclude digits")
    cls.add_argument("--no-symbols",   dest="symbols",   action="store_false",
                     help="Exclude symbols")
    cls.set_defaults(uppercase=True, lowercase=True, digits=True, symbols=True)

    # ── Minimums ──────────────────────────────────────────────────────────────
    mins = p.add_argument_group("Minimum character counts")
    mins.add_argument("--min-upper",  type=int, default=1, metavar="N",
                      help="Min uppercase chars (default: 1)")
    mins.add_argument("--min-lower",  type=int, default=1, metavar="N",
                      help="Min lowercase chars (default: 1)")
    mins.add_argument("--min-digit",  type=int, default=1, metavar="N",
                      help="Min digits (default: 1)")
    mins.add_argument("--min-symbol", type=int, default=1, metavar="N",
                      help="Min symbols (default: 1)")

    # ── Exclusions ────────────────────────────────────────────────────────────
    excl = p.add_argument_group("Exclusions")
    excl.add_argument("--no-ambiguous", dest="exclude_ambiguous", action="store_true",
                      help="Exclude ambiguous chars: 0 O o I l 1")
    excl.add_argument("--no-similar",   dest="exclude_similar",   action="store_true",
                      help="Exclude visually similar chars across fonts")
    excl.add_argument("--exclude",      dest="exclude_chars", default="",
                      metavar="CHARS", help="Custom characters to exclude, e.g. '{}[]'")
    excl.add_argument("--no-repeat",    action="store_true",
                      help="Disallow repeated characters in the password")
    excl.add_argument("--custom-symbols", default="",
                      metavar="CHARS", help="Use only these symbols instead of the default set")

    # ── Modes ─────────────────────────────────────────────────────────────────
    mode = p.add_argument_group("Generation modes")
    mode.add_argument("--pronounceable", action="store_true",
                      help="Generate a phonetically pronounceable password")
    mode.add_argument("--passphrase",    action="store_true",
                      help="Generate a word-based passphrase (like Bitwarden / XKCD)")
    mode.add_argument("--words",  type=int, default=4,
                      metavar="N", help="Number of words in passphrase (default: 4)")
    mode.add_argument("--separator", default="-",
                      metavar="SEP", help="Word separator in passphrase (default: '-')")
    mode.add_argument("--wordlist", metavar="FILE",
                      help="Path to custom word list (one word per line)")

    # ── Output ────────────────────────────────────────────────────────────────
    out = p.add_argument_group("Output")
    out.add_argument("--analyse",  "--analyze", action="store_true",
                     help="Show entropy analysis and strength meter")
    out.add_argument("--copy",     action="store_true",
                     help="Copy the first generated password to clipboard")
    out.add_argument("-o", "--output", metavar="FILE",
                     help="Save all passwords to a file")
    out.add_argument("--no-banner", action="store_true",
                     help="Suppress the ASCII banner")
    out.add_argument("--quiet", "-q", action="store_true",
                     help="Print only the password(s), no extras")

    return p


# ── Main ──────────────────────────────────────────────────────────────────────

def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    profile = Profile(
        length           = args.length,
        uppercase        = args.uppercase,
        lowercase        = args.lowercase,
        digits           = args.digits,
        symbols          = args.symbols,
        exclude_ambiguous= args.exclude_ambiguous,
        exclude_similar  = args.exclude_similar,
        custom_symbols   = args.custom_symbols,
        exclude_chars    = args.exclude_chars,
        min_upper        = args.min_upper,
        min_lower        = args.min_lower,
        min_digit        = args.min_digit,
        min_symbol       = args.min_symbol,
        count            = args.count,
        pronounceable    = args.pronounceable,
        passphrase       = args.passphrase,
        words            = args.words,
        separator        = args.separator,
        wordlist         = args.wordlist,
        no_repeat        = args.no_repeat,
    )

    if not args.quiet and not args.no_banner:
        print_banner()

    # Validate
    if not any([profile.uppercase, profile.lowercase, profile.digits, profile.symbols]):
        print(c("  Error: At least one character class must be enabled.", C.RED), file=sys.stderr)
        return 1

    try:
        passwords = generate_multiple(profile)
    except ValueError as e:
        print(c(f"  Error: {e}", C.RED), file=sys.stderr)
        return 1

    if args.quiet:
        for pw in passwords:
            print(pw)
        return 0

    # Header
    if not args.no_banner:
        mode_name = (
            "Passphrase"    if profile.passphrase    else
            "Pronounceable" if profile.pronounceable else
            "Standard"
        )
        print(c(f"  Mode     : {mode_name}", C.DIM))
        if not profile.passphrase:
            print(c(f"  Length   : {profile.length}", C.DIM))
        print(c(f"  Count    : {profile.count}", C.DIM))
        print()

    for i, pw in enumerate(passwords):
        print_password(pw, i, profile.count, profile)

    if args.analyse and passwords:
        print_analysis(passwords[0], profile)

    # Copy
    if args.copy:
        ok = copy_to_clipboard(passwords[0])
        if ok:
            print(c("\n  ✔ Copied to clipboard!", C.GREEN))
        else:
            print(c("\n  ✘ Clipboard copy failed (no clipboard tool found).", C.YELLOW))

    # Save
    if args.output:
        save_to_file(passwords, args.output)

    if not args.analyse:
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())