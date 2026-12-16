"""Hindi and Hinglish phrasings of the instant commands.

People in India mix Hindi and English when they talk to a computer: "neeche
scroll karo", "Safari kholo", "agla tab", "नीचे स्क्रॉल करो". `to_english`
rewrites such a phrase to the English instant command it means ("scroll down",
"open Safari", "next tab"), and `instant.match` then treats it like any other
request: same grammar, same safety gate, same mode. No model call, no key.

Only exact, short phrasings match. Anything longer, or anything that reads
like a task ("Anna ko reply likho", "Chrome mein gmail kholo"), returns None
and goes to the model, which reads Hindi fine on its own.

This module has no imports from the rest of the package, so it can be tested
alone.
"""

from __future__ import annotations

import re
from typing import Callable, Optional, Union

_KARO = r"(?:karo|kar\s+do|kar\s+de|kariye|kijiye|karein|karen|karna|kar|करो|कर\s+दो|कर\s+दे|करिए|करिये|कीजिए|कीजिये|करें|करना|कर)"
_KHOLO = (
    r"(?:kholo|khol\s+do|khol\s+de|kholiye|kholein|kholen|kholna|khol|खोलो|खोल\s+दो|खोल\s+दे|खोलिए|खोलिये|खोलें|खोलना|खोल)"
)
_JAO = r"(?:jao|jaao|jaiye|chalo|चलो|जाओ|जाइए|जाइये)"
_DOWN = r"(?:neeche|niche|neche|नीचे)"
_UP = r"(?:upar|uper|oopar|ऊपर|उपर)"
_SCROLL = r"(?:scroll|स्क्रॉल|स्क्रोल)"
_TAB = r"(?:tab|टैब)"
_PAGE = r"(?:page|panna|पेज|पन्ना)"
_CLICK = r"(?:click|क्लिक)"

# Leading and trailing politeness: "zara neeche scroll karo na", "kripya ...".
_PREFIX = re.compile(r"^(?:(?:zara|jara|kripya|kripaya|please|arre|are|bhai|yaar|ज़रा|जरा|कृपया|प्लीज़|प्लीज)[,\s]+)+", re.I)
_SUFFIX = re.compile(r"(?:[,\s]+(?:na|naa|please|yaar|bhai|to|ना|प्लीज़|प्लीज))+$", re.I)

# Words that make a phrase a task for the model, not something to type or open
# as is: postpositions and joiners ("Anna ko", "Chrome mein", "aur phir").
_TASKY = re.compile(
    r"(?:^|\s)(?:ko|ka|ki|ke|mein|me|main|par|pe|se|aur|phir|fir|wala|wali|wale|liye|ek|yeh|ye|woh|wo|mera|meri|mere"
    r"|को|का|की|के|में|पर|पे|से|और|फिर|वाला|वाली|वाले|लिए|एक|यह|ये|वह|वो|मेरा|मेरी|मेरे)(?:\s|$)|[,;:!?।]",
    re.I,
)

_AMOUNT = {
    "thoda": " a bit",
    "thoda sa": " a bit",
    "thodi": " a bit",
    "halka": " a bit",
    "थोड़ा": " a bit",
    "थोड़ा सा": " a bit",
    "bahut": " a lot",
    "zyada": " a lot",
    "jyada": " a lot",
    "बहुत": " a lot",
    "ज़्यादा": " a lot",
    "ज्यादा": " a lot",
    "aur": " more",
    "और": " more",
}
_AMOUNT_RX = "(?:" + "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in sorted(_AMOUNT, key=len, reverse=True)) + ")"

_COUNT = {
    "ek": "one",
    "do": "two",
    "teen": "three",
    "char": "four",
    "chaar": "four",
    "paanch": "five",
    "panch": "five",
    "एक": "one",
    "दो": "two",
    "तीन": "three",
    "चार": "four",
    "पांच": "five",
    "पाँच": "five",
}
_COUNT_RX = "(?:" + "|".join(map(re.escape, _COUNT)) + ")"


def _direction(word: str) -> str:
    return "down" if re.fullmatch(_DOWN, word, re.I) else "up"


def _scroll(m: "re.Match[str]") -> str:
    amount = re.sub(r"\s+", " ", (m.group("amt") or "").strip().lower())
    return "scroll " + _direction(m.group("dir")) + _AMOUNT.get(amount, "")


def _pages(m: "re.Match[str]") -> str:
    count = (m.group("n") or "").lower()
    if count in ("aadha", "adha", "आधा"):
        return f"scroll {_direction(m.group('dir'))} half a page"
    return f"scroll {_direction(m.group('dir'))} {_COUNT.get(count, 'one')} page"


def _name(m: "re.Match[str]") -> Optional[str]:
    name = m.group("name").strip()
    return None if not name or _TASKY.search(name) else "open " + name


def _typed(m: "re.Match[str]") -> Optional[str]:
    body = m.group("body").strip()
    if not body:
        return None
    quoted = len(body) >= 2 and body[0] in "\"'“" and body[-1] in "\"'”"
    if not quoted and (m.groupdict().get("needs_quotes") is not None or _TASKY.search(body)):
        return None  # "Anna ko reply likho" is a task; quote text to type it
    return "type " + body


Rule = tuple  # (compiled pattern, replacement string or function)
_R = re.I | re.S


def _rules() -> list:
    amt = rf"(?:(?P<amt>{_AMOUNT_RX})\s+)?"
    return [
        # scroll: "neeche scroll karo", "scroll neeche", "thoda neeche karo", "upar jao"
        (rf"{amt}(?P<dir>{_DOWN}|{_UP})\s+{_SCROLL}(?:\s+{_KARO})?", _scroll),
        (rf"{amt}{_SCROLL}\s+(?P<dir>{_DOWN}|{_UP})(?:\s+{_KARO})?", _scroll),
        (rf"{_SCROLL}\s+{amt}(?P<dir>{_DOWN}|{_UP})(?:\s+{_KARO})?", _scroll),
        (rf"{amt}(?P<dir>{_DOWN}|{_UP})\s+(?:{_KARO}|{_JAO})", _scroll),
        # pages: "ek page neeche", "neeche do page", "aadha page upar", "agla page"
        (
            rf"(?:(?P<n>{_COUNT_RX}|aadha|adha|आधा)\s+)?{_PAGE}\s+(?P<dir>{_DOWN}|{_UP})(?:\s+(?:{_KARO}|{_JAO}))?",
            _pages,
        ),
        (rf"(?P<dir>{_DOWN}|{_UP})\s+(?P<n>{_COUNT_RX}|aadha|adha|आधा)\s+{_PAGE}(?:\s+(?:{_KARO}|{_JAO}))?", _pages),
        (rf"(?:agla|agli|अगला|अगली)\s+{_PAGE}", "page down"),
        (rf"(?:pichla|pichhla|pichli|पिछला|पिछली)\s+{_PAGE}", "page up"),
        # tabs
        (rf"(?:agla|agli|अगला|अगली)\s+{_TAB}(?:\s+(?:{_KHOLO}|{_JAO}|dikhao|दिखाओ))?", "next tab"),
        (rf"(?:pichla|pichhla|pichli|पिछला|पिछली)\s+{_TAB}(?:\s+(?:{_KHOLO}|{_JAO}|dikhao|दिखाओ))?", "previous tab"),
        (rf"(?:naya|nayi|nai|नया|नई)\s+{_TAB}(?:\s+{_KHOLO})?", "new tab"),
        # browser moves
        (rf"(?:wapas|vapas|waapas|peeche|piche|वापस|पीछे)\s+{_JAO}", "go back"),
        (rf"(?:aage|age|आगे)\s+{_JAO}", "go forward"),
        (rf"(?:(?:page|पेज)\s+)?(?:reload|refresh|रीलोड|रिफ्रेश|रीफ्रेश)\s+{_KARO}", "reload"),
        (rf"(?:undo|अनडू)\s+{_KARO}", "undo"),
        # zoom
        (rf"(?:zoom\s+in|ज़ूम\s+इन|जूम\s+इन|bada|badaa|बड़ा)\s+{_KARO}", "zoom in"),
        (rf"(?:zoom\s+out|ज़ूम\s+आउट|जूम\s+आउट|chhota|chota|छोटा)\s+{_KARO}", "zoom out"),
        # click at the pointer
        (rf"(?:(?:yahan|yaha|idhar|yahin|यहाँ|यहां|इधर)\s+)?{_CLICK}\s+{_KARO}", "click"),
        (rf"(?:double|डबल)[\s-]+{_CLICK}\s+{_KARO}", "double click"),
        (rf"(?:right|राइट)[\s-]+{_CLICK}\s+{_KARO}", "right click"),
        # repeat the last scroll
        (r"(?:phir\s+se|fir\s+se|dobara|dubara|ek\s+baar\s+aur|ek\s+bar\s+aur|फिर\s+से|दोबारा|एक\s+बार\s+और)", "again"),
        (r"(?:thoda|thoda\s+sa|थोड़ा|थोड़ा\s+सा)\s+(?:aur|और)", "a little more"),
        (r"(?:aur|और)", "more"),
        # type: "hello type karo", "type karo hello", '"namaste" likho'
        (rf"(?P<body>.+?)\s+(?:type|टाइप)\s+{_KARO}", _typed),
        (rf"(?:type|टाइप)\s+{_KARO}\s+(?P<body>.+)", _typed),
        (r"(?P<needs_quotes>)(?P<body>.+?)\s+(?:likho|likh\s+do|likhiye|लिखो|लिख\s+दो|लिखिए)", _typed),
        (r"(?P<needs_quotes>)(?:likho|likhiye|लिखो|लिखिए)\s+(?P<body>.+)", _typed),
        # open: "Safari kholo", "Downloads folder khol do", "kholo Notes"
        (rf"(?P<name>.+?)\s+{_KHOLO}", _name),
        (rf"{_KHOLO}\s+(?P<name>.+)", _name),
    ]


_RULES = [(re.compile(rx, _R), out) for rx, out in _rules()]
_Out = Union[str, Callable[["re.Match[str]"], Optional[str]]]


def to_english(text: str) -> Optional[str]:
    """The English instant command a Hindi or Hinglish phrase means, or None.

    None means "not one of ours": the caller keeps the text as it is.
    """
    if not isinstance(text, str) or "\n" in text.strip() or len(text) > 400:
        return None
    s = text.strip().rstrip(" .!।").strip()
    s = _PREFIX.sub("", s)
    s = _SUFFIX.sub("", s).strip()
    if not s:
        return None
    for pattern, out in _RULES:
        m = pattern.fullmatch(s)
        if m is None:
            continue
        result = out if isinstance(out, str) else out(m)
        if result is not None:
            return result
        # A matched shape that reads like a task: stop, do not try looser rules.
        return None
    return None
