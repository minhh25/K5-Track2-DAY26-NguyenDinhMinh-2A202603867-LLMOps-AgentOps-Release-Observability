"""Đọc lại bằng chứng từ Langfuse bằng Observations API v2 và Scores API v3."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from dotenv import load_dotenv
from langfuse import get_client

ROOT = Path(__file__).resolve().parents[1]


def main():
    load_dotenv(ROOT / '.env')
    client = get_client()
    start, end = datetime.now(timezone.utc) - timedelta(days=1), datetime.now(timezone.utc)
    observations = []
    cursor = None
    try:
        while True:
            page = client.api.observations.get_many(
                fields='core,basic', limit=1000, cursor=cursor,
                from_start_time=start, to_start_time=end)
            observations.extend(page.data)
            cursor = page.meta.cursor
            if not cursor:
                break
        expected = {}
        for path in sorted((ROOT / 'submission/reports').glob('*.json')):
            report = json.loads(path.read_text())
            if not report.get('traced') or 'items' not in report:
                continue
            name = Path(report['bundle']['path']).stem
            for item in report['items']:
                expected[item['trace_id']] = {'bundle':name, 'ticket_id':item['ticket_id'],
                    'report':path.name, 'run_label':report['run_label']}
        found = {o.trace_id for o in observations}
        missing = set(expected) - found
        assert not missing, f'Trace chưa xuất hiện: {sorted(missing)}'
        rows=[]
        for o in observations:
            if o.trace_id in expected and expected[o.trace_id]['ticket_id'] not in ('T002','T003','T011'):
                continue
            rows.append({
                **expected.get(o.trace_id, {}), 'trace_id':o.trace_id, 'observation_id':o.id,
                'name':o.name, 'type':o.type, 'version':o.version,
                'url':f'https://cloud.langfuse.com/project/{o.project_id}/traces/{o.trace_id}'})
        scores = client.api.scores_v3.get_many_v3(name='user-feedback', fields='core,details,subject',
            from_timestamp=start, to_timestamp=end)
        result={'ticket_traces_confirmed':len(expected), 'observations':rows,
                'feedback_scores':[s.model_dump(mode='json',by_alias=True) for s in scores.data]}
        (ROOT/'submission/evidence/langfuse-confirmed.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
        print(f'Đã xác nhận {len(expected)} trace ticket trên Langfuse.')
        print(f'Đã đọc {len(scores.data)} score user-feedback.')
        for row in rows:
            if 'bundle' not in row or row['name']=='triage':
                print(json.dumps(row,ensure_ascii=False))
    finally:
        client.flush()


if __name__=='__main__':
    main()
