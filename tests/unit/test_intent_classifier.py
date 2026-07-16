from app.services.ai.intent_classifier import Intent, IntentClassifier


def test_greeting():
    c = IntentClassifier()
    assert c.classify("Salom") == Intent.GREETING
    assert c.classify("Привет!") == Intent.GREETING
    assert c.classify("hi there") == Intent.GREETING


def test_thanks():
    c = IntentClassifier()
    assert c.classify("Rahmat") == Intent.THANKS
    assert c.classify("спасибо большое") == Intent.THANKS


def test_goodbye():
    c = IntentClassifier()
    assert c.classify("xayr") == Intent.GOODBYE
    assert c.classify("bye") == Intent.GOODBYE


def test_tracking_keyword_or_code():
    c = IntentClassifier()
    assert c.classify("track MN12345678CN") == Intent.TRACKING
    assert c.classify("MN12345678CN") == Intent.TRACKING
    assert c.classify("kuzatish kerak") == Intent.TRACKING


def test_question_default():
    c = IntentClassifier()
    assert c.classify("yetkazib berish narxi qancha?") == Intent.QUESTION


def test_other_short():
    c = IntentClassifier()
    assert c.classify("ok") == Intent.OTHER
    assert c.classify("") == Intent.OTHER
