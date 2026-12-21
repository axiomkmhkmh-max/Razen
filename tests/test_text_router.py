from razen.interaction.router import TextRouter, normalize_phrase


def test_persian_normalization():
    assert normalize_phrase("  دنیای من؟ ") == "دنیای من"
    assert normalize_phrase("كِتاب") == "کتاب"


def test_exact_phrase_resolution():
    router = TextRouter()
    handler = object()
    router.register("profile", {"دنیای من", "my world"}, handler)
    assert router.resolve("دنیای من") is not None
    assert router.resolve("MY WORLD").handler is handler
    assert router.resolve("دنیای من لطفا") is None


def test_duplicate_phrases_are_rejected():
    router = TextRouter()
    router.register("one", {"دنیای من"}, object())
    try:
        router.register("two", {"دنیای من"}, object())
    except ValueError:
        pass
    else:
        raise AssertionError("Expected phrase collision")
