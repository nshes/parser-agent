# parser-agent

버그바운티 파이프라인의 parser agent. 버그 리포트 원문을 후속 검증 단계가 쓸 수 있는
구조화된 claim JSON으로 변환한다. Solar Pro 3를 사용한다.

## 로컬 실행

```powershell
pip install -r requirements.txt
copy .env.example .env   # UPSTAGE_API_KEY 채워 넣기
uvicorn parser_service:app --host 0.0.0.0 --port 8001
```

## 엔드포인트

- `GET /health` — `{"status": "ready"}` 또는 `{"status": "working (job-id)"}`
- `POST /invoke` — 오케스트레이터가 호출하는 표준 엔드포인트.
  ```json
  { "report_id": "RPT-CURL-0001", "trace_id": "...", "request_id": "..." }
  ```
  `report_id`로 허브(`GET /db/workflows/{report_id}`)에서 `input.raw_report_txt`를 직접 조회해 처리한다.
  응답: `{"status_code": 200, "message": "parser completed", "output": {...}}`
- `POST /parse` — 로컬 테스트/수동 호출용. `raw_report_txt`를 직접 받는다.

## Docker

```powershell
docker build -t parser-agent .
docker run --env-file .env -p 8001:8001 parser-agent
```

이 레포는 PM 플랫폼과 Git 연동돼 있어, `main` 브랜치에 push하면 자동 빌드+배포된다.

## 동작

원문을 받아 `title`, `vuln_type`, `affected_software`/`affected_version`, `reporter`,
`cited_user_defined_functions`/`cited_library_functions`/`cited_headers`/`cited_commits`, `poc_present`/`poc_code`, `repro_steps`,
`claimed_impact` 등으로 구조화한다. 리포트 내용의 진위는 판단하지 않고, 명시된 내용만
있는 그대로 추출한다 (지어내지 않음). 처리 결과를 허브의
`POST /db/workflows/{report_id}/agents/parser/invocations`로 기록.
