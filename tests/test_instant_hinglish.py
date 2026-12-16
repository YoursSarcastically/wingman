"""Hindi and Hinglish instant commands map to the same intents as English."""

import pytest

from wingman import instant
from wingman.hinglish import to_english


@pytest.mark.parametrize(
    ("said", "english"),
    [
        ("neeche scroll karo", "scroll down"),
        ("zara thoda neeche scroll karo na", "scroll down a bit"),
        ("नीचे स्क्रॉल करो", "scroll down"),
        ("upar jao", "scroll up"),
        ("bahut neeche karo", "scroll down a lot"),
        ("Safari kholo", "open Safari"),
        ("Downloads folder khol do", "open Downloads folder"),
        ("agla tab", "next tab"),
        ("pichla tab", "previous tab"),
        ("zoom in karo", "zoom in"),
        ("chhota karo", "zoom out"),
        ("click karo", "click"),
        ("double click karo", "double click"),
        ("hello type karo", "type hello"),
        ('"namaste" likho', 'type "namaste"'),
        ("ek page neeche", "scroll down one page"),
        ("aadha page upar", "scroll up half a page"),
        ("undo karo", "undo"),
    ],
)
def test_hinglish_matches_like_english(said, english):
    assert to_english(said) == english
    assert instant.match(said, platform="macos") == instant.match(english, platform="macos")
    assert instant.match(said, platform="macos") is not None


@pytest.mark.parametrize(
    "said",
    ["Chrome mein gmail kholo", "Anna ko reply likho", "namaste likho", "mera resume kholo", "Anna ko email bhejo"],
)
def test_tasks_go_to_the_model(said):
    assert to_english(said) is None
    assert instant.match(said, platform="macos") is None


def test_browser_only_shortcuts_keep_their_rule():
    assert instant.match("wapas jao", platform="macos", app="Notes") is None
    assert instant.match("wapas jao", platform="macos", app="Safari") == instant.match(
        "go back", platform="macos", app="Safari"
    )
    assert instant.match("naya tab kholo", platform="macos", app="Google Chrome") is not None


def test_english_is_untouched():
    assert to_english("scroll down") is None
    assert to_english("open Safari") is None
