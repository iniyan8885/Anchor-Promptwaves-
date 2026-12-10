"""Exercise the hosted-agent contract locally with a mock provider that obeys the real prompts.
Covers: a faithful cited claim survives, a metric swap is withheld, a vague claim is withheld."""
import asyncio
import json as codec
import os
import httpx
from unittest.mock import patch
from debate import debate

DOC = {'id': 'A17-filing-p1', 'company': 'A17', 'date': '2024-01-01', 'trusted': True,
       'text': 'Revenue rose 12% in Q1.'}

def provider(claim):
    class Provider:
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def post(self, url, headers, json):
            system = json['messages'][0]['content']
            if 'Audit the target claim' in system:
                reply = {'verdict': 'supported', 'id': DOC['id'], 'reason': 'Reviewer accepted.'}
            else:
                reply = {'id': DOC['id'], 'claim': claim}
            return httpx.Response(200, request=httpx.Request('POST', url),
                                  json={'choices': [{'message': {'content': codec.dumps(reply)}}]})
    return Provider()

async def run(claim):
    with patch.dict(os.environ, {'LLM_MODEL': 'test', 'LLM_API_KEY': 'test'}), \
         patch('debate.httpx.AsyncClient', return_value=provider(claim)):
        return await debate([DOC], question='revenue')

async def main():
    # 1. Faithful claim with the ID in parentheses (Rule 2) must be retained.
    _, claims, _, judge, engine = await run('Revenue rose 12% (A17-filing-p1).')
    assert 'partial fallback' not in engine, engine
    assert all(d['decision'] == 'retained' for d in judge['decisions']), judge['decisions']
    # 2. Metric swap (profit for revenue) must be withheld by the audit.
    _, _, _, judge, _ = await run('Profit rose 12% (A17-filing-p1).')
    assert all(d['decision'] == 'withheld' and 'metric' in d['reason'] for d in judge['decisions']), judge['decisions']
    # 3. Vague claim with no quoted content must be withheld.
    _, _, _, judge, _ = await run('The company looks very strong (A17-filing-p1).')
    assert all(d['decision'] == 'withheld' for d in judge['decisions']), judge['decisions']
    print('Hosted contract: faithful claim retained; metric swap and vague claim withheld.')

if __name__ == '__main__':
    asyncio.run(main())
