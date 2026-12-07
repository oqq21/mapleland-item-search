"""Basic catalog stats for the representative search result."""
from html import escape

from your_app.common.query_utils import _normalize_search_text
from your_app.domain.search_rules import LABELS, number
from your_app.processing.packet_search import BASE_COLUMNS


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
    heading = '<div class="item-summary-label">대표 기본옵</div>'
    if item is None:
        return ''

    level = number(item.get('reqLevel'), -1)
    name = escape(str(item['itemName']))
    level_html = f'<span class="item-summary-level">{level}제</span>' if level >= 0 else ''
    if 1_000_000 <= number(item.get('itemCode')) < 2_000_000:
        fields = [('명중' if s == 'ACC' else LABELS[s], BASE_COLUMNS[s]) for s in (
            'PAD', 'MAD', 'STR', 'DEX', 'INT', 'LUK', 'ACC', 'EVA',
            'SPEED', 'JUMP', 'PDD', 'MDD', 'HP', 'MP',
        )]
        fields.append(('기본 업횟', '업횟'))
        cells = []
        for label, field in fields:
            value = number(item.get(field), None)
            muted = ' item-stat-muted' if value in (None, 0) else ''
            cells.append(f'<div class="item-stat{muted}"><dt>{escape(label)}</dt>'
                         f'<dd>{value if value is not None else "—"}</dd></div>')
        stats = f'<dl class="item-summary-grid">{"".join(cells)}</dl>'
    else:
        stats = '<div class="item-summary-note">기본 장비 스탯 없음</div>'
    return (f'<section class="item-summary" aria-label="대표 아이템 기본옵">{heading}'
            f'<div class="item-summary-title"><strong>{name}</strong>{level_html}</div>'
            f'{stats}</section>')
