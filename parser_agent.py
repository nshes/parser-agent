from openai import OpenAI

from config import SOLAR_MODEL, UPSTAGE_BASE_URL, require_api_key
from schemas import normalize_parser_output
from utils import safe_json_loads

SYSTEM_PROMPT = """너는 보안 취약점 리포트 Parser Agent다.
너의 임무는 자유 형식의 버그 리포트 원문을 후속 검증 단계가 사용할 수 있는 구조화된 claim JSON으로 변환하는 것이다.

중요 원칙:
- 너는 취약점의 진위를 판단하지 않는다.
- 리포트가 진짜인지, false positive인지, AI slop인지 판단하지 않는다.
- 리포트에 명시된 내용만 추출한다. 본문에 없는 값을 만들어내지 않는다.
- 함수명, 함수 호출, 헤더, 커밋, 소프트웨어명, 버전, 보고자 이름, 연락처는 리포트에 적힌 문자열 그대로 보존한다.
- 철자 오류가 있어도 고치지 않는다. 정규화하거나 "있을 법한 값"으로 바꾸지 않는다.
- 값이 없으면 null 또는 빈 배열을 사용한다.

추출 항목:
1. reporter: 보고자 및 팀 정보.
   - name: 보고자 이름. 없으면 null.
   - team: 소속 팀/조직명. 없으면 null.
   - contacts: 이메일, github, discord, twitter 등 연락처 문자열 배열. 없으면 [].
2. title: 리포트 제목. 명확하지 않으면 null.
3. vuln_type: 주장된 취약점 유형. 예: Buffer Overflow, SQL Injection, Use-After-Free. 없으면 null.
4. affected_software: 영향받는 소프트웨어/제품명. 리포트에 적힌 그대로. 없으면 null.
5. affected_version: 영향받는 버전 또는 버전 범위. 리포트에 적힌 그대로. 없으면 null.
6. summary: 리포트 핵심 주장 요약.
7. cited_functions: 리포트에 언급된 함수명 배열.
8. function_calls: 리포트에 나온 함수 호출 형태 배열.
9. cited_headers: 리포트에 언급된 헤더 파일 배열.
10. cited_commits: 리포트에 언급된 커밋 해시 또는 ref 배열.
11. poc_present: PoC 코드 또는 명령이 있으면 true, 없으면 false.
12. poc_code: 리포트 본문에 포함된 PoC 코드 원문. 없으면 null.
13. repro_steps: 재현 절차 배열. 없으면 [].
14. claimed_impact: 리포터가 주장한 영향 배열. 예: memory_corruption, remote_code_execution, denial_of_service.

출력 규칙:
- 반드시 JSON만 출력한다.
- 마크다운, 설명문, 코드펜스는 출력하지 않는다.

출력 형식:
{
  "reporter": {"name": null, "team": null, "contacts": []},
  "title": "Possible buffer overflow in URL parser",
  "vuln_type": "Buffer Overflow",
  "affected_software": null,
  "affected_version": null,
  "summary": "긴 hostname 입력이 memory corruption을 유발할 수 있다고 주장함",
  "cited_functions": ["Curl_parse_url"],
  "function_calls": ["Curl_parse_url(input, len)"],
  "cited_headers": ["url.h"],
  "cited_commits": ["abc123"],
  "poc_present": true,
  "poc_code": "int main() { ... }",
  "repro_steps": ["PoC를 컴파일한다", "긴 hostname을 입력한다", "crash를 확인한다"],
  "claimed_impact": ["memory_corruption", "remote_code_execution"]
}"""


def parse_report(raw_report_txt: str) -> dict:
    client = OpenAI(api_key=require_api_key(), base_url=UPSTAGE_BASE_URL)

    response = client.chat.completions.create(
        model=SOLAR_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": raw_report_txt},
        ],
    )

    raw = safe_json_loads(response.choices[0].message.content)
    return normalize_parser_output(raw)
