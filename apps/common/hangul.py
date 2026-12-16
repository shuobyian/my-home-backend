CHOSEONG = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"


def _char_matches(target, q):
    if target == q:
        return True
    code = ord(target) - 0xAC00
    return 0 <= code < 11172 and CHOSEONG[code // 588] == q


def matches_search(text, query):
    """부분 문자열 검색에 초성 검색을 더한다. 예: "ㄴㅂ", "노ㅂ" 모두 "노블레스"에 맞는다."""
    return any(
        all(_char_matches(text[i + j], q) for j, q in enumerate(query)) for i in range(len(text) - len(query) + 1)
    )


def filter_by_name(queryset, field, query):
    """초성이 없으면 DB의 contains로, 있으면 이름을 읽어 파이썬에서 걸러 낸 뒤 id로 다시 좁힌다."""
    if not any(c in CHOSEONG for c in query):
        return queryset.filter(**{f"{field}__contains": query})
    # ponytail: 초성 검색은 이름 전체를 읽어 걸러 낸다. 물품이 수만 개로 늘면 초성 컬럼을 따로 두기
    ids = [pk for pk, name in queryset.values_list("pk", field) if matches_search(name, query)]
    return queryset.filter(pk__in=ids)
