from evaluate import normalize, score

def test_string_normalization():
    assert normalize("  SKU-101  ") == "sku-101"

def test_exact_answer_scoring():
    assert score({"answer": 3}, 3)
    assert not score({"answer": 3}, 2)
    assert score({"answer": "Red"}, " red ")
