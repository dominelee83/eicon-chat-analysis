# e-ICON 학생 팀 채팅 분석: 연구 발표 자료

e-ICON 국제 대회에 참가한 학생 팀(고등부 H1–H10, 중등부 M5)의 메신저 채팅을 분석한 연구 자료입니다. 대회 단계에 따라 대화의 의미가 어떻게 바뀌는지(통시적 임베딩), 학생끼리 그리고 학생과 멘토의 대화가 얼마나 가까워지는지(수렴 지표), 참여 구조(학생 발화량, 참여 균형, 멘토 비중)가 결선 진출과 어떤 관계가 있는지를 다룹니다.

## 발표 자료 (GitHub Pages)

- 발표 슬라이드(index.html): https://dominelee83.github.io/eicon-chat-analysis/
- PDF판: https://dominelee83.github.io/eicon-chat-analysis/eicon_report.pdf

발표 슬라이드는 29장이며, 순수 JavaScript와 SVG로 만든 인터랙티브 차트가 들어 있습니다(추가 라이브러리 없이 동작). `index.html`을 내려받아 브라우저에서 직접 열어도(오프라인) 똑같이 동작합니다.

슬라이드는 방향키나 클릭으로 넘길 수 있고, 주소 끝의 `#번호`로 특정 슬라이드를 바로 열 수 있습니다.

점선 밑줄이 있는 통계·분석 용어를 누르면 설명이 뜹니다. `G` 키로 용어 목록 전체를, `O` 키로 슬라이드 전체 보기를 열 수 있습니다.

## 폴더 구성

```
.
├── index.html              발표 슬라이드 (29장, 인터랙티브)
├── eicon_report.pdf        발표 슬라이드 PDF
├── assets/                 슬라이드용 CSS·JS·그림, data/(차트용 집계 데이터 JSON·data.js)
├── notebook/
│   ├── analysis.ipynb      분석 노트북 (실행 결과 저장본)
│   └── analysis_colab.ipynb Google Colab 실행용 노트북 (출력 제거)
├── report/
│   ├── 분석_설명자료.md     분석 설명 보고서 (v2)
│   ├── 분석_설명자료.docx   분석 설명 보고서 (v2, Word)
│   ├── figures/            보고서 그림 fig01–fig28
│   └── results/            결과표 CSV (팀 단위 집계값)
├── src/                    분석·문서 생성에 쓴 파이썬 스크립트
└── README.md
```

## 데이터와 개인정보

- 원본 채팅 자료와 가명 처리한 대화 CSV는 학생·멘토의 개인정보 보호를 위해 이 저장소에 넣지 않았습니다.
- 개인정보를 삭제한 채팅 CSV(`eicon_messages_deid.csv`, Colab 노트북이 읽는 자료)도 이 공개 저장소에는 포함하지 않았습니다.
- 그래서 `notebook/analysis.ipynb`는 저장해 둔 실행 결과(표와 그림)를 보는 용도이며, 대화 자료 없이는 처음부터 다시 실행할 수 없습니다.
- `notebook/analysis_colab.ipynb`는 Google Colab에서 실행하도록 만든 노트북이며 출력은 지워져 있습니다. 실행하려면 별도로 제공되는 `eicon_messages_deid.csv`가 필요합니다.
- 노트북, 보고서, 결과표, 그림에 나오는 참여자는 모두 가명(예: H1_S1) 또는 팀 코드로만 표시되어 있고, 대화 원문은 들어 있지 않습니다.

## 라이선스

All rights reserved. 저작권자의 허락 없이 복제·배포·수정할 수 없습니다.
