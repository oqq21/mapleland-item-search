"""Behavior checks against the final search requirements, including boundaries."""
import pandas as pd
import pytest
from tests.test_search_v2 import row
from your_app.domain.search_rules import color_key, color_score, predicted_color, gem_profile, evaluate_gems
from your_app.processing.packet_search import filter_packet_rows, packet_view, search_packet_data, prepare_rows, filter_display_rows
from your_app.gui.search_table import render_table


@pytest.mark.parametrize('sheet,job,context,required,optional',[
    ('신발','전사','',{'STR','DEX','ACC'},set()),
    ('장갑','법사','',{'INT','LUK'},{'HP','EVA'}),
    ('신발','법사','',{'INT','LUK'},{'HP','EVA','SPEED'}),
    ('전신','궁수','',{'STR','DEX'},{'HP','EVA'}),
    ('장갑','도적','',{'DEX','LUK'},{'HP','EVA'}),
    ('신발','도적','섀도어',{'STR','DEX','LUK'},set()),
    ('모자','해적','',{'STR','DEX'},{'HP','EVA'}),
    ('창','전사','',{'PAD','STR'},{'DEX','ACC'}),
    ('완드','법사','',{'MAD','INT'},{'LUK','EVA'}),
    ('활','궁수','',{'PAD','DEX'},{'STR','EVA'}),
    ('석궁','궁수','',{'PAD','DEX'},{'STR','EVA'}),
    ('아대','도적','',{'PAD','LUK'},{'DEX','EVA','HP'}),
    ('단검','도적','',{'PAD','LUK'},{'STR','DEX'}),
    ('너클','해적','',{'PAD','STR'},{'DEX','ACC'}),
    ('총','해적','',{'PAD','DEX'},{'STR','EVA','HP'}),
])
def test_all_class_gem_profiles(sheet,job,context,required,optional):
    actual_required,actual_optional,applicable=gem_profile(sheet,job,(),context)
    assert applicable and actual_required==required and actual_optional==optional


@pytest.mark.parametrize('value,expected',[(-1,'gray'),(0,'white'),(5,'white'),(6,'blue'),(22,'blue'),(23,'purple'),(39,'purple'),(40,'yellow'),(54,'yellow'),(55,'lime'),(69,'lime'),(70,'red')])
def test_every_name_color_boundary(value,expected):
    assert color_key(value)==expected


def test_color_uses_magic_and_hidden_stats_but_not_base():
    r=row(base_INT=100,add_MAD=20,add_PDD=1,add_MDD=1,add_EVA=1,add_MP=20,gem_INT=5)
    assert color_score(r)==30
    assert packet_view(pd.DataFrame([r])).iloc[0]['_아이템색']=='purple'


def test_prediction_limits_and_equipped_items():
    assert predicted_color(row(add_DEX=25))=='yellow'
    assert predicted_color(row(add_DEX=24))==''
    assert predicted_color(row(sheet='활',add_PAD=27))=='yellow'
    assert predicted_color(row(sheet='활',add_PAD=26))==''
    assert predicted_color(row(add_DEX=30,option_codes='26011'))==''
    assert predicted_color(row(sheet='귀고리',add_DEX=30))==''


@pytest.mark.parametrize('token,fields,expected',[
    ('전6',{'total_STR':1,'total_DEX':2,'total_ACC':3},True),
    ('궁3',{'total_STR':1,'total_DEX':2},True),
    ('도5',{'total_DEX':2,'total_LUK':3},True),
    ('단6',{'total_STR':1,'total_DEX':2,'total_LUK':3},True),
    ('법사10',{'total_INT':1,'total_LUK':2,'total_MAD':7},True),
    ('인트8',{'total_INT':1,'total_MAD':7},True),
    ('법신0',{'add_INT':-1,'add_LUK':1,'add_MAD':0},True),
    ('신점6',{'total_STR':1,'total_DEX':2,'total_ACC':3,'add_DEX':-1,'add_ACC':0},False),
    ('신민6',{'total_STR':1,'total_DEX':2,'total_ACC':3,'add_DEX':-1,'add_ACC':0},True),
    ('법지10',{'total_INT':1,'total_LUK':2,'total_MAD':7,'add_INT':1,'add_LUK':1},True),
    ('법행10',{'total_INT':1,'total_LUK':2,'total_MAD':7,'add_INT':1,'add_LUK':1},True),
])
def test_each_stat_sum_and_work_direction(token,fields,expected):
    assert bool(len(filter_packet_rows(pd.DataFrame([row(**fields)]),[token])))==expected


def test_optional_grade_and_useless_gem_do_not_invalidate_valid_armor():
    result=evaluate_gems(row(option_codes='26008,26011,16006',unit_price=200_000_000),{})
    assert result['gem_valid'] and '(HP<b class="gem-lower">20</b>)' in result['gem_html']
    useless=evaluate_gems(row(option_codes='26008,26011,26010',unit_price=200_000_000),{'26010':99_000_000})
    assert useless['gem_valid'] and useless['recognized_gem_cost']==6_750_000


def test_catalog_mage_shoes_include_speed_in_gem_value():
    shoes = row(itemCode=1072209, 직업='법사', option_codes='26009,26010,16004', unit_price=100_000_000)
    result = evaluate_gems(shoes, {'16004': 10_000_000})
    assert result['gem_valid'] and result['recognized_gem_cost'] == 18_250_000
    assert 'style="color:#006b3c" title="중급">(이속' in result['gem_html']


def test_only_recognized_gems_count_in_displayed_cost_and_deduction():
    prices={'26008':2_000_000,'26011':1_000_000,'26010':10_000_000}
    view=packet_view(pd.DataFrame([row(option_codes='26008,26011,26010',unit_price=1_000_000)]),prices=prices)
    assert view.iloc[0]['보석가(만)']==975
    assert view.iloc[0]['보석제외가(만)']==-875
    html=render_table(view)
    assert 'gem-cell gem-white' in html
    assert 'gem-price-warning gem-difference-warning' in html
    assert '방어구 보석 비중 80% 이상' in html


@pytest.mark.parametrize('mesos,expected',[(0,0),(4999,0),(5000,1),(14999,1),(15000,2),(1005000,101),(-4999,0),(-5000,-1),(-15000,-2)])
def test_price_display_rounds_half_up_in_man_units(mesos,expected):
    from your_app.common.display_format import price_in_man
    assert price_in_man(mesos)==expected


def test_compact_stats_and_work_count_do_not_add_columns():
    from your_app.gui.search_table import COLUMNS
    source=row(itemName='테스트 신발',total_DEX=7,add_DEX=24,total_upgrade_left=2,total_work_count=3,unit_price=123455000)
    view=packet_view(pd.DataFrame([source]));record=view.iloc[0]
    assert record['아이템']=='테스트 신발'
    assert record['총스탯']=='덱7 업2 [ 24 ]'
    assert 'class="upgrade-left"' in record['_총스탯HTML'] and '>업2</span>' in record['_총스탯HTML']
    assert record['판매가(만)']==12346
    assert source['unit_price']==123455000
    assert not {'추가옵 합','업횟','작횟'} & set(view.columns)
    assert not {'추가옵 합','업횟','작횟'} & set(COLUMNS)
    rendered=render_table(view)
    assert '12,346' in rendered and '12,345.5' not in rendered
    assert '<th scope="col">업횟</th>' not in rendered
    assert '덱7 <span class="upgrade-left"' in rendered
    source.update(total_upgrade_left=0,total_work_count=0,option_codes='26011')
    record=packet_view(pd.DataFrame([source])).iloc[0]
    assert record['총스탯']=='덱7 ▪▪▪' and record['아이템']=='테스트 신발'
    assert 'aria-label="보석 장착">▪▪▪</span>' in record['_총스탯HTML']
    assert 'upgrade-left' not in record['_총스탯HTML']


def test_equipped_marker_is_display_only_and_warning_is_not_lost():
    equipped=row(total_DEX=7,option_codes='26011')
    view=packet_view(pd.DataFrame([equipped,row(total_DEX=7)]))
    assert view.iloc[0]['총스탯'].endswith('▪▪▪')
    assert not view.iloc[1]['총스탯'].endswith('▪▪▪')
    assert equipped['total_DEX']==7
    html=render_table(view)
    assert 'white-space:nowrap' in html and '보석 장착' in html
    assert '필수 누락' in html
    assert '무효 사유</th>' in html
    clean=render_table(packet_view(pd.DataFrame([row()])))
    assert '무효 사유</th>' not in clean


def test_fast_sale_boundary_and_completed_red_priority():
    view=packet_view(pd.DataFrame([
        row(status='completed',_sale_duration_seconds=59),
        row(status='completed',_sale_duration_seconds=120),
        row(status='completed',_sale_duration_seconds=121),
        row(status='completed',_sale_duration_seconds=pd.NA),
    ]))
    assert view['_빠른판매'].tolist()==[True,True,False,False]
    assert view.iloc[0]['판매소요']=='59초'
    html=render_table(view)
    assert html.count('<tr class="fast">')==2 and html.count('<tr class="completed">')==2


@pytest.mark.parametrize('seconds,display',[(59,'59초'),(60,'60초'),(100,'100초'),(101,'2분'),(120,'2분'),(179,'2분'),(180,'3분'),(3599,'59분'),(3600,'1시간')])
def test_sale_duration_shows_seconds_through_one_hundred(seconds,display):
    from your_app.processing.packet_search import format_sale_duration
    assert format_sale_duration(row(status='completed',_sale_duration_seconds=seconds))==display


def test_expired_listing_not_treated_as_completed():
    view=packet_view(pd.DataFrame([row(_expiry_at=pd.Timestamp('2020-01-01'))]))
    assert view.iloc[0]['상태']=='만료'
    assert '남은 시간' not in view.columns and '만료 예정' not in view.columns


def test_status_buttons_separate_expired_from_selling_and_completed():
    frame=prepare_rows(pd.DataFrame([
        row(itemCode=1,internal_time='2026-11-10 09:00:00'),
        row(itemCode=2,internal_time='2026-11-10 11:00:00'),
        row(itemCode=3,status='completed',internal_time='2026-11-10 09:00:00'),
    ]))
    now=pd.Timestamp('2026-11-10 10:00:00')
    assert filter_display_rows(frame,'만료',now=now).itemCode.tolist()==[1]
    assert filter_display_rows(frame,'판매중',now=now).itemCode.tolist()==[2]
    assert filter_display_rows(frame,'판매완료',now=now).itemCode.tolist()==[3]
    assert len(filter_display_rows(frame,'전체',now=now))==3


def test_missing_sale_duration_is_visible_and_has_reason():
    from your_app.processing.packet_search import deduplicate_active_completed
    _,completed,_=deduplicate_active_completed(pd.DataFrame(),pd.DataFrame([row(status='completed')]))
    view=packet_view(completed)
    assert view.iloc[0]['판매소요']=='미확인'
    assert view.iloc[0]['_시간설명']=='연결할 판매중 자료 없음'
    assert '연결할 판매중 자료 없음' in render_table(view)


@pytest.mark.parametrize('seconds,days,assumed',[(0,None,False),(86400,1,True),(86401,3,False),(259200,3,False),(259201,None,False)])
def test_registration_uses_one_day_for_short_unknown_window(seconds,days,assumed):
    from your_app.processing.packet_search import add_packet_times
    expiry=pd.Timestamp('2026-11-13 23:50:00')
    captured=expiry-pd.Timedelta(seconds=seconds)
    actual=add_packet_times(pd.DataFrame([row(captured_at=str(captured),internal_time=str(expiry))])).iloc[0]
    assert actual['_registration_assumed']==assumed
    if days is None:
        assert pd.isna(actual['_registered_at'])
    else:
        assert actual['_registered_at']==expiry-pd.Timedelta(days=days)


def test_unconfirmed_one_day_listing_gets_duration():
    from your_app.processing.packet_search import add_packet_times,deduplicate_active_completed
    f=add_packet_times(pd.DataFrame([row(internal_time='2026-11-12 10:00:00')]))
    assert f.iloc[0]['_registered_at']==pd.Timestamp('2026-11-09 10:00:00')
    active=pd.DataFrame([row(captured_at='2026-11-10 10:30:00',internal_time='2026-11-11 10:00:00')])
    completed=pd.DataFrame([row(status='completed',captured_at='2026-11-10 12:00:10',internal_time='2026-11-10 12:00:00')])
    _,linked,_=deduplicate_active_completed(active,completed)
    assert linked.iloc[0]['_sale_duration_seconds']==7200
    assert linked.iloc[0]['_time_reason']=='등록기간 1일로 계산'
    active['listing_days']=1
    _,linked,_=deduplicate_active_completed(active,completed)
    assert linked.iloc[0]['_sale_duration_seconds']==7200
    assert linked.iloc[0]['_time_reason']==''


@pytest.mark.parametrize('tokens,include_gems',[
    (['공100'],False),(['덱~8'],False),(['궁3~10'],False),(['법신0'],False),
    (['도7~'],True),(['신점0'],False),(['업0','작5'],False),(['완작'],False),
])
def test_parquet_predicate_matches_in_memory_filter(tmp_path,tokens,include_gems):
    source=pd.DataFrame([row(itemCode=1,total_PAD=100,total_DEX=2,total_STR=1,gem_LUK=5),row(itemCode=2,total_PAD=101,total_DEX=8,total_LUK=1)])
    active=tmp_path/'active.parquet';completed=tmp_path/'completed.parquet'
    source.to_parquet(active);source.iloc[:0].to_parquet(completed)
    expected=filter_packet_rows(prepare_rows(source),tokens,include_gems).itemCode.tolist()
    actual,_=search_packet_data(active,completed,[1,2],tokens,include_gems)
    assert sorted(actual.itemCode.tolist() if not actual.empty else [])==sorted(expected)
