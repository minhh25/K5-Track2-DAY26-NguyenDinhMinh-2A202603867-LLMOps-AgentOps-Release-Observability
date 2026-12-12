"""Kiểm tra luồng CP1 bằng model cục bộ; không thay thế bằng chứng Langfuse."""
import asyncio
from contextlib import contextmanager

import pytest

pytest.importorskip('google.adk')
pytest.importorskip('langfuse')
pytest.importorskip('openinference.instrumentation.google_adk')


def test_adk_tools_pipeline_state_and_feedback(monkeypatch):
    import google.adk.agents as agents
    from google.adk.models.base_llm import BaseLlm
    from google.adk.models.llm_response import LlmResponse
    from google.genai import types
    import part1_adk_tracing as part1

    prompts = []
    calls = []
    real_agent = agents.Agent
    real_hello = part1.say_hello

    def say_hello():
        calls.append('say_hello')
        return real_hello()

    class LocalModel(BaseLlm):
        async def generate_content_async(self, llm_request, stream=False):
            instruction = str(llm_request.config.system_instruction)
            prompts.append(instruction)
            if 'Always call say_hello' in instruction:
                has_result = any(part.function_response for content in llm_request.contents
                                 for part in (content.parts or []))
                if not has_result:
                    part = types.Part(function_call=types.FunctionCall(name='say_hello', args={}))
                else:
                    part = types.Part(text='Hello Langfuse 👋')
            elif 'Gather two short facts' in instruction:
                part = types.Part(text='FACT_ONE: traces. FACT_TWO: scores.')
            else:
                assert 'FACT_ONE: traces. FACT_TWO: scores.' in instruction
                part = types.Part(text='Langfuse provides traces and scores.')
            yield LlmResponse(content=types.Content(role='model', parts=[part]))

    def agent_factory(**kwargs):
        kwargs['model'] = LocalModel(model='offline-adk-test')
        return real_agent(**kwargs)

    class LocalSpan:
        def update(self, **kwargs):
            pass

    class LocalClient:
        def __init__(self):
            self.scores = []
            self.trace_id = None

        @contextmanager
        def start_as_current_observation(self, **kwargs):
            self.trace_id = kwargs['trace_context']['trace_id']
            yield LocalSpan()

        def create_score(self, **kwargs):
            self.scores.append(kwargs)

    monkeypatch.setattr(part1, 'say_hello', say_hello)
    monkeypatch.setattr(agents, 'Agent', agent_factory)
    client = LocalClient()
    asyncio.run(part1.run_part1_google_adk(client))
    assert len(calls) == 3
    assert len(client.trace_id) == 32
    assert client.scores == [{
        'trace_id':client.trace_id, 'name':'user-feedback', 'value':1,
        'data_type':'NUMERIC', 'comment':'The answer was helpful.'}]
    assert any('FACT_ONE: traces. FACT_TWO: scores.' in prompt for prompt in prompts)
