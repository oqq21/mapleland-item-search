"""Basic catalog stats for the representative search result."""
from html import escape

from your_app.common.query_utils import _normalize_search_text
from your_app.domain.search_rules import number

BASIC_STATS = (
    ('공', '공'), ('마', '마'), ('힘', '힘'), ('덱', '덱'),
    ('인트', '인'), ('럭', '럭'), ('명중', '명'),
)


def representative_item(matched, rows, query):
    if matched.empty:
        return None
    exact = matched.loc[matched.itemName_search.eq(_normalize_search_text(query))]
    candidates = exact if not exact.empty else matched
    by_code = candidates.set_index('itemCode', drop=False)
    if not rows.empty:
        matching_rows = rows.loc[rows.itemCode.isin(by_code.index), 'itemCode']
        if not matching_rows.empty:
            return by_code.loc[matching_rows.iloc[0]].to_dict()
    return candidates.iloc[0].to_dict()


def render_basic_stats(item):
    if item is None:
        return ''
    stats = [f'<span>{label}{value}</span>' for label, field in BASIC_STATS
             if (value := number(item.get(field)))]
    if not stats:
        return ''
    name = escape(str(item['itemName']), quote=True)
    return f'<div class="item-summary" aria-label="대표 아이템 기본옵" title="{name}">{" ".join(stats)}</div>'
