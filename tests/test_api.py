import pytest
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def test_health():
    d = client.get('/health').json()
    assert d['status'] == 'ok' and d['data_source'] == 'csv'
    assert d['hotels'] == len(main.HOTELS) == 1483
    assert d['datasets']['global'] == 1492   # real count, no longer hardcoded


def test_hotels_list_filters_and_limit_validation():
    r = client.get('/hotels', params={'city': 'Lahore', 'limit': 3})
    assert r.status_code == 200 and 0 < len(r.json()) <= 3
    assert client.get('/hotels', params={'limit': 0}).status_code == 422
    assert client.get('/hotels', params={'limit': -3}).status_code == 422
    assert client.get('/hotels', params={'limit': 500}).status_code == 422


def test_hotel_detail_and_404():
    hid = main.HOTELS.iloc[0]['hotel_id']
    r = client.get(f'/hotels/{hid}')
    assert r.status_code == 200 and 'aspects' in r.json()
    assert client.get('/hotels/NOPE').status_code == 404
    assert client.get('/hotels/G-99999').status_code == 404
    assert client.get('/hotels/G-abc').status_code == 404


def test_recommend_parses_natural_language():
    d = client.post('/recommend', json={
        'query': 'Hotel in Lahore under 50 thousand', 'top_n': 3}).json()
    assert d['parsed']['city'] == 'Lahore' and d['parsed']['max_price'] == 50000
    assert 0 < len(d['results']) <= 3
    assert all(r['city'] == 'Lahore' for r in d['results'])


def test_recommend_empty_body_and_no_match():
    assert client.post('/recommend', json={}).status_code == 200
    d = client.post('/recommend', json={'city': 'Atlantis'}).json()
    assert d['results'] == []


def test_recommend_rating_relax_returns_notice():
    # Gap 5: no Multan hotel is rated 5.0, so a 5.0 rating filter used
    # to return a silent empty list. Now it must relax and say so.
    # (Was Karachi + 4.99 until batch 3 rated KHI-465 Sea Shell Inn
    # 5.0, so Karachi no longer triggers the relax path.)
    d = client.post('/recommend', json={'city': 'Multan',
                                        'min_rating': 5.0}).json()
    assert len(d['results']) > 0
    assert d['notice'] and 'rating filter' in d['notice']


@pytest.mark.parametrize('body', [
    {'top_n': -1}, {'top_n': 0}, {'top_n': 100000}, {'dataset': 'bogus'},
    {'aspect_source': 'bogus'}, {'max_price': -5}, {'min_rating': 11}])
def test_recommend_rejects_invalid_input(body):
    assert client.post('/recommend', json=body).status_code == 422


@pytest.mark.parametrize('src', ['blend', 'baseline', 'transformer'])
def test_all_aspect_sources(src):
    r = client.post('/recommend', json={'query': 'Lahore', 'aspect_source': src})
    assert r.status_code == 200 and r.json()['aspect_source'] == src


def test_global_dataset_and_star_filter_now_works():
    base = client.post('/recommend', json={
        'query': 'Hotels in Italy', 'dataset': 'global', 'top_n': 50}).json()
    assert base['parsed']['country'] == 'Italy' and base['results']
    hi = client.post('/recommend', json={
        'query': 'Hotels in Italy', 'dataset': 'global', 'top_n': 50,
        'min_rating': 4.5}).json()
    # 4.5 stars == 9.0 reviewer score; the filter used to compare 4.5 to 0-10
    assert all(r['overall_rating'] >= 8.95 for r in hi['results'])
    assert len(hi['results']) < len(base['results'])
    assert client.get('/countries').json()['countries']
    assert client.get(base['results'][0]['hotel_id'].join(['/hotels/', ''])
                      ).status_code == 200


def test_absa_endpoint():
    d = client.post('/absa', json={
        'review_text': 'The staff was friendly but the room was dirty.'}).json()
    assert d['staff']['label'] == 'Positive'
    assert d['room']['label'] == 'Negative'
    assert client.post('/absa', json={'review_text': ''}).json() == {}
    assert client.post('/absa', json={}).status_code == 422


def test_chat_rule_backend_and_validation():
    d = client.post('/chat', json={
        'message': 'Lahore me 30000 se kam hotel'}).json()
    assert d['trace'] and d['backend'].startswith('rule-based')
    assert client.post('/chat', json={'message': ''}).status_code == 422
    assert client.post('/chat', json={'message': 'x',
                                      'backend': 'gpt'}).status_code == 422


def test_chat_ollama_down_is_503_not_500():
    r = client.post('/chat', json={'message': 'hi', 'backend': 'ollama',
                                   'ollama_model': 'does-not-matter'})
    # Ollama is not running in CI/sandbox -> clean 503 with a helpful message
    if r.status_code != 200:
        assert r.status_code == 503 and 'Ollama' in r.json()['detail']


def test_search_validation():
    assert client.post('/search', json={'query': ''}).status_code == 422
    assert client.post('/search', json={'query': 'x', 'k': 0}).status_code == 422
    assert client.post('/search', json={'query': 'x', 'mode': 'bad'}).status_code == 422


def test_search_semantic_and_hybrid():
    """Needs the ONNX embedding model (downloaded by ChromaDB on first use)."""
    r = client.post('/search', json={'query': 'quiet family hotel', 'k': 5})
    if r.status_code == 503:
        pytest.skip('embedding model unavailable (needs internet on first run)')
    assert r.status_code == 200 and r.json()['results']
    closed = main._closed_ids()
    assert not any(x['hotel_id'] in closed for x in r.json()['results'])
    dups = main._duplicate_ids()
    assert not any(x['hotel_id'] in dups for x in r.json()['results'])
    h = client.post('/search', json={'query': 'family hotel Lahore',
                                     'mode': 'hybrid'})
    assert h.status_code == 200 and h.json()['results']


def test_evaluation_endpoint_reads_live_results():
    r = client.get('/evaluation')
    assert r.status_code == 200
    d = r.json()
    rec = d['recommender_pakistani']
    assert rec['n_queries'] == 12
    blend = rec['mean_metrics_by_variant']['blend']
    assert 0 < blend['P@10'] <= 1 and 0 < blend['NDCG@10'] <= 1
    # enrichment effect: Karachi/Peshawar now rated, so P@10 must beat
    # the pre-enrichment 0.425
    assert blend['P@10'] > 0.425
    assert d['rag']['hit_at_5'] > 0.66  # was 0.6667 before the re-rank
    assert d['agent']['first_tool_accuracy'] == 1.0
    # honest labels: CF section must say the data is simulated
    assert 'SIMULATED' in d['collaborative_filtering']['note']
    # evaluation dates come from the CSVs' stamped `date` column, not
    # file mtime: on Vercel the packaged files carry a fixed
    # 2018-10-20 mtime, which is wrong (caught live 2026-12-10)
    for section in d.values():
        if isinstance(section, dict) and section.get('evaluated'):
            assert section['evaluated'].startswith('2026'), section
    assert rec['evaluated'] == '2026-12-10'


def test_dataset_stats_endpoint_is_live_not_hardcoded():
    r = client.get('/dataset-stats')
    assert r.status_code == 200
    pk = r.json()['pakistani']
    assert pk['total_hotels'] == 1483
    # batch 3 enrichment (2026-12-10): rated 198 -> 503 active, priced
    # 111 -> 210 active; 7 rated rows sit on duplicate rows, so they do
    # not count toward the active totals
    assert pk['rated_hotels'] == 503
    assert pk['priced_hotels'] == 210
    assert pk['active_hotels'] == 1461  # 1483 - 14 closed - 8 duplicates
    assert pk['permanently_closed'] == 14
    assert pk['duplicate_hotels'] == 8
    assert pk['per_city']['Karachi'] == 549  # 3 closed + 3 duplicates out
    assert pk['per_city']['Peshawar'] == 75  # PEW-073 closed excluded
    assert pk['review_count'] == 82
    assert r.json()['global']['total_hotels'] == 1492
