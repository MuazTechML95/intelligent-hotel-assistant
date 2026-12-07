import pytest
from hotel_assistant import agent, data_loader


@pytest.fixture(scope='module')
def ctx():
    return agent.AgentContext(data_loader.load_hotels(),
                              data_loader.load_aspect_blend())


@pytest.mark.parametrize('q', ['family hotel in Islamabad',
                               'hotel in Faisalabad', 'hotel in Hyderabad'])
def test_city_names_do_not_trigger_negative_filter(q):
    assert not agent.NEG_WORDS.search(q)


@pytest.mark.parametrize('q', ['no bad reviews please', 'negative na hon',
                               'koi kharab review nah ho'])
def test_real_negative_words_still_trigger(q):
    assert agent.NEG_WORDS.search(q)


def test_empty_recommendation_does_not_crash(ctx):
    assert agent.execute_tool('recommend_hotels',
                              {'city': 'Atlantis'}, ctx) == []


def test_llm_style_string_arguments_are_coerced(ctx):
    res = agent.execute_tool('recommend_hotels',
                             {'city': 'Lahore', 'max_price': '30,000',
                              'top_n': '3'}, ctx)
    assert 0 < len(res) <= 3


def test_bad_tool_args_return_error_not_exception(ctx):
    assert 'error' in agent.execute_tool('get_hotel_details', {}, ctx)
    assert 'error' in agent.execute_tool('nope', {}, ctx)


def test_rule_backend_runs(ctx):
    out = agent.chat('Lahore me 30000 se kam hotel', ctx)
    assert out['trace'] and out['answer']


def test_extract_tool_call_handles_nested_args():
    t = ('Sure! {"tool": "recommend_hotels", "args": '
         '{"city": "Lahore", "max_price": 30000}} done')
    call = agent.OllamaBackend._extract_tool_call(t)
    assert call['tool'] == 'recommend_hotels'
    assert call['args']['max_price'] == 30000
    assert agent.OllamaBackend._extract_tool_call('plain answer {x}') is None


def test_ollama_loop_executes_tools_then_answers(ctx, monkeypatch):
    replies = iter([
        'I will search. {"tool": "recommend_hotels", "args": '
        '{"city": "Lahore", "max_price": "30000"}}',
        'Final answer in Roman Urdu.'])
    be = agent.OllamaBackend()
    monkeypatch.setattr(be, '_chat', lambda messages: next(replies))
    out = be.run('Lahore hotel', ctx)
    assert out['answer'] == 'Final answer in Roman Urdu.'
    assert out['trace'][0]['tool'] == 'recommend_hotels'
    assert out['trace'][0]['result_count'] > 0


def test_unreachable_ollama_raises_backend_unavailable(ctx):
    be = agent.OllamaBackend(base_url='http://127.0.0.1:9')  # nothing listens
    with pytest.raises(agent.BackendUnavailable):
        be.run('hi', ctx)
