from apps.common.hangul import matches_search


def test_matches_substring_choseong_and_mixed():
    assert matches_search("노블레스 상자", "블레")
    assert matches_search("노블레스 상자", "ㄴㅂㄹ")
    assert matches_search("노블레스 상자", "노ㅂ")
    assert matches_search("노블레스 상자", "ㅅㅈ")


def test_rejects_non_matching():
    assert not matches_search("노블레스", "ㄴㄹ")
    assert not matches_search("노블레스", "ㅂ노")
    assert not matches_search("앰플", "앰플앰")
