# 한국어 번역본 (참조용)

`.claude/skills/data-analyst/`(영문 스킬)의 문서를 한국어로 옮겨 둔
디렉터리입니다. **읽기용 참조 문서이며 스킬이 아닙니다.** 설치되는 스킬은
영문판 하나뿐이고, 이 디렉터리는 어떤 설치 경로에도 들어가지 않습니다.
디렉터리 구조와 파일명은 원본과 1:1로 대응합니다. 단, `SKILL.md`의 번역은
`SKILL.ko.md`입니다.

## 디렉터리 구조

```
translations/ko/
├── README.md                          ← 이 파일
└── data-analyst/
    ├── SKILL.ko.md                    ← .claude/skills/data-analyst/SKILL.md
    ├── data-loading.md
    ├── data-exploration.md
    ├── data-cleaning.md
    ├── data-transformation.md
    ├── indexing-selection.md
    ├── merging-joining.md
    ├── time-series.md
    ├── statistical-analysis.md
    ├── performance-optimization.md
    ├── visualization.md
    ├── nested-box-plot.md
    ├── interactive-charts.md
    ├── html-svg-charts.md
    ├── discrete-numeric.md
    ├── advanced-pandas.md
    ├── collinearity-diagnostics.md
    ├── feature-importance.md
    ├── importance-methods.md
    ├── root-cause-analysis.md
    ├── rca-causal-analysis.md
    ├── rca-commonality.md
    ├── rca-d5-verification.md
    ├── rca-qualitative.md
    ├── rca-reporting.md
    ├── rca-wafer-spatial.md
    └── scripts/
        └── README.md                  ← 진단 프로브 안내 (코드는 영문 원본에만 있음)
```

## 번역 원칙

1. **코드 블록은 그대로 유지** — 함수명, 변수명, API 호출, 라이브러리
   명(pandas, numpy, scikit-learn 등)은 번역하지 않습니다. 코드 안의
   한글 주석은 자연스러운 한국어로 작성하되 영문 코드와 명확히
   구분되도록 합니다.

2. **기술 용어는 한국어 + 괄호 영문 병기 (최초 등장 시)** — 검색 가능성과
   원본 문서 참조 편의를 위해 첫 등장에는 `다중공선성(multicollinearity)`
   처럼 영문을 병기하고, 이후에는 한국어 용어만 사용합니다.

3. **문서 구조는 영문 원본과 동일하게 유지** — 섹션 번호, 헤더 레벨,
   순서, 표의 행 수까지 동일하게 번역하여 영문 원본 업데이트 시
   diff 기반으로 동기화할 수 있도록 합니다.

4. **고유명사/제품명은 원어 유지** — Anthropic, Plotly, XGBoost, SHAP,
   PyArrow, Ridge, Lasso 등은 영문 그대로 사용합니다.

5. **`scripts/*.py`는 복사하지 않음** — 실행 코드는 영문 원본
   `.claude/skills/data-analyst/scripts/`에만 둡니다. 이 디렉터리는 실행되지
   않으므로 사본을 두면 동기화 부담만 늘어납니다. `scripts/`에서는
   `README.md`만 번역합니다.

6. **프론트매터도 그대로 옮김** — `SKILL.ko.md`의 `name`은 영문과 같은
   `data-analyst`이고, `description`·`compatibility`·`metadata`는 번역합니다.
   어떤 도구도 이 파일을 읽지 않으므로 이름 충돌은 생기지 않습니다.

7. **`evals/`와 `LICENSE.txt`는 옮기지 않음** — 평가 시나리오와 라이선스
   원문은 영문 원본에만 둡니다.

## 유지보수 흐름

영문 원본이 업데이트되면 다음 절차로 한국어 본을 동기화합니다:

```bash
# 1. 영문 원본의 변경 diff 확인
git log -p -- .claude/skills/data-analyst/data-exploration.md

# 2. 변경된 섹션을 한국어 본에서 찾아 번역
$EDITOR translations/ko/data-analyst/data-exploration.md

# 3. 한국어 본 변경사항을 같은 commit에 포함하지 말고
#    "Sync Korean translation: <원본 commit hash>" 메시지로 별도 커밋
git add translations/ko/data-analyst/data-exploration.md
git commit -m "Sync Korean translation: <영문 원본 commit hash>"
```

동기화 뒤에는 코드 블록이 영문과 같은지, 헤더와 표 행 수가 같은지 확인합니다.

## 설치하지 않는 이유와 장치

예전에는 이 번역을 `data-analyst-ko`라는 별도 스킬로 함께 설치했습니다.
그러자 두 가지 문제가 생겼습니다.

- 같은 요청에 영문·한국어 두 스킬이 함께 후보로 올라 서로 경쟁했습니다.
  모델은 영문 지침을 읽고도 사용자의 언어로 답하므로 설치는 하나로 충분합니다.
- 원본 폴더 이름(`data-analyst`)과 `name`(`data-analyst-ko`)이 달라 이식형
  규격(디렉터리 이름 == `name`)을 어겼습니다.

그래서 이 번역은 설치 대상에서 빼고 참조용으로만 둡니다. 설치되지 않게 하는
장치는 세 가지입니다.

1. `.claude/skills/` 밖(`translations/ko/`)에 둡니다.
2. `.claude-plugin/marketplace.json`에 넣지 않습니다.
3. 메인 파일 이름을 `SKILL.ko.md`로 둡니다. skills CLI는 매니페스트 외에도
   하위 폴더를 뒤져 `SKILL.md`를 찾으므로, 파일 이름이 `SKILL.md`이면
   위치와 상관없이 설치 후보가 됩니다.

레이아웃을 바꾼 뒤에는 `npx skills add <저장소 경로> -l --full-depth`로
`data-analyst` 하나만 보이는지 확인합니다.

## 용어 일관성 사전(요약)

| 영문 | 한국어 (병기 표기) |
|---|---|
| feature | 피처 (feature) |
| target | 타겟 (target) / 종속변수 |
| column | 칼럼 (column) / 열 |
| row | 행 |
| missing value, null | 결측값 (null) |
| duplicate | 중복 |
| outlier | 이상치 (outlier) |
| correlation | 상관계수 |
| multicollinearity | 다중공선성 (multicollinearity) |
| skewness | 왜도 (skewness) |
| kurtosis | 첨도 (kurtosis) |
| regression | 회귀 |
| standardized coefficient (β) | 표준화 계수 (β) |
| Variance Inflation Factor (VIF) | 분산팽창인수 (VIF) |
| imputation | 대체 / 결측 대체 |
| attenuation | 감쇄 |
| change-point detection (CPD) | 변화점 탐지 (CPD) |
| root cause analysis (RCA) | 근본 원인 분석 (RCA) |
| categorical | 범주형 |
| numerical | 수치형 |
| ordinal | 순서형 |
| holdout | 홀드아웃 (holdout) |
| permutation importance | 순열 중요도 (permutation importance) |
| informative missingness | 정보 있는 결측 (informative missingness) |
| tautology | 동어반복 (tautology) |
| leaf (nested box plot) | 칸 (leaf) — 가장 안쪽 인자 수준 조합 |
| set point | 설정값 (set point) |
| lack of fit | 적합결여 (lack of fit) |
