# RCA 인과 추론과 계획된 실험

RCA에서 상관과 인과의 구분. 관측·소급 툴킷(DAG, 상류 추적, DiD, 성향점수
매칭, dowhy)과 계획된 실험 툴킷(ANOVA / Tukey / 효과 크기)을 모두 포함합니다.

## 목차

- 배제: 역인과 / 공통 원인 / 선택 편향 / 시간 불일치
- 최소 DAG 구축
- 상류 추적 — 드러난 인자에 그 자체의 원인이 있을 때 (매개 vs 대리, 계층 인과 탐색)
- 이중차분법 (DiD)
- 성향 점수 매칭
- `dowhy` — 명시적 가정을 가진 원칙적 인과 추론
- **§ 4.5: 발생 원인 vs 유출 원인** (두 질문 프로토콜)
- DOE / ANOVA — 계획된 실험
- 효과 크기: 통계적 유의성 vs 실용적 유의성

이 파일을 읽는 경우: "X가 Y의 이동을 *일으켰는가*", "반사실 추정",
"레시피 변경을 롤백해야 하는가", "찾아낸 인자를 움직이는 것은
무엇인가", "DOE를 수행했는데 무엇이 중요했는가" 관련 작업. `root-cause-analysis.md` § 1 (CPD가 pre/post 윈도우 제공)과
`rca-commonality.md` (DiD / dowhy에 넣을 후보 원인 발굴)와 함께
사용하세요.

## 배제부터

핵심 규칙: **예측은 인과가 아닙니다.** X가 Y를 일으켰다고 주장하기
전에 다음을 배제하세요:

1. **역인과** — Y가 먼저 변하고 X가 따라온 것은 아닌가?
2. **공통 원인** — X와 Y를 모두 변하게 만드는 상류의 Z가 있는가?
3. **선택 편향** — X가 위험 모집단에 과대 표집되었는가?
4. **시간 불일치** — X의 변화가 실제로 Y의 이동에 *선행*했는가?

## 최소 DAG (방향 비순환 그래프) 구축

SHAP / 공통성으로 떠오른 모든 후보 원인 X에 대해, 직접 최소 DAG를
그리세요:
```
   recipe_change ──→ chamber_pressure ──→ defect_rate
        │                  │
        ▼                  ▼
   tool_uptime ←──────→ wafer_temp
```
그런 다음 뒷문 경로(backdoor path)를 식별합니다: 차단되지 않은 공통
조상을 통해 X에서 Y로 가는 모든 경로는 교란변수입니다. 해결책은 (a)
교란변수를 조건화, (b) 도구 변수 찾기, 또는 (c) 보고서에 한계를
명시하는 것입니다.

## 상류 추적 — 드러난 인자에 그 자체의 원인이 있을 때

공통성, SHAP, CPD는 흔히 직접 인자 `a`(챔버 압력, 소결 수축률)를
드러내지만, 조치할 수 있는 원인은 그것을 움직이는 상류의 `b`(레시피
설정값, 분말 로트)인 경우가 많습니다. "압력이 높았다"는 왜 높았는지
알기 전까지 근본 원인이 아닙니다. 아래 단계를 순서대로 진행하세요.
대부분은 3단계에서 정리됩니다.

**0. 왜 `a`만 드러났는지 묻기.** 이유마다 해결책이 다릅니다:

| `b`를 놓친 이유 | 해결책 |
|---|---|
| `b`가 다른 시스템(자재 로트, 앞 공정)에 있어 조인된 적이 없음 | 로트 계보 조인을 상류로 확장 (`merging-joining.md`) |
| `b`가 `a`의 공선 클러스터 멤버로 탈락함 | 공정 순서로 대표를 선택 (`rca-commonality.md`) |
| `b`가 로트 단위나 범주형이거나, `a`보다 며칠 먼저 움직임 | 둘을 같은 단위로 집계하고, pre/post 윈도우를 공정 리드타임만큼 넓힘 |
| `a`가 제어 변수임 | 조작 변수(히터 출력, 밸브 개도)를 확인 — 제어 루프는 `a`를 일정하게 붙잡고 대신 액추에이터를 움직임 |

**1. `a`의 부모 후보는 데이터가 아니라 구조에서 뽑기.** 앞 공정
단계에서 측정한 변수(라우팅 / MES)만 `a`를 움직일 수 있으니 하류
변수는 모두 제외합니다. FMEA 원인 사슬과 공정 → 구조 → 물성 연결로
후보를 더합니다. 시간 순서는 가장 강력한 제약이면서 비용도 들지
않습니다.

**2. 재귀 — `a`를 타겟으로.** `a`를 결과로, 상류 후보만 피처로 두고
같은 파이프라인을 다시 돌립니다: `a`에 CPD(`root-cause-analysis.md`
§ 1), 그다음 공통성. 원인의 시작은 `a`의 시작보다 앞서야 하므로
CUSUM 시작 시점을 비교하세요. 데이터로 하는 5-Why이며, 한 번 돌 때마다
한 단계씩 내려갑니다(`rca-qualitative.md` § 통계적 반증이 결합된 5-Why).

**3. 매개인가, 대리인가?** 후보 `b`가 생기면 `a`가 무엇인지
검정합니다. 답에 따라 시정 조치가 달라집니다:

| 다른 하나를 고정하면… | 구조 | D6 / D7에 주는 의미 |
|---|---|---|
| `b`를 고정하면 `a`가 결과를 더 예측하지 못함 | `b → a`, `b → 결과` — `a`는 **대리(proxy)** | `a`를 제어해도 효과 없음; `b`에 조치 |
| `a`를 고정하면 `b`가 결과를 더 예측하지 못함 | `b → a → 결과` — `a`는 **매개(mediator)** | `a`를 제어하면 불량을 봉쇄(D3 / D6); D7의 근본은 `b` |
| 둘 다 여전히 예측함 | 부분 매개 | 두 경로 모두 조치 필요 |
| `b`와 `a`가 너무 공선이라 분리 불가 (\|r\| ≥ 0.95) | 관측으로는 분리 불가 | 6단계 — 개입 |

```python
import numpy as np
import pandas as pd
from scipy import stats


def partial_corr(x, y, z):
    """Pearson r(x, y | z)와 그 p-값 (df = n - 3)."""
    x, y, z = (np.asarray(v, dtype=float) for v in (x, y, z))
    Z = np.column_stack([np.ones_like(z), z])
    ex = x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]
    ey = y - Z @ np.linalg.lstsq(Z, y, rcond=None)[0]
    r = float(np.corrcoef(ex, ey)[0, 1])
    dof = len(x) - 3
    t = r * np.sqrt(dof / max(1e-12, 1.0 - r * r))
    return r, float(2 * stats.t.sf(abs(t), dof))


def mediator_or_proxy(df, upstream, proximate, outcome, *,
                      alpha=0.05, inseparable_r=0.95):
    """`proximate`(분석이 드러낸 인자)가 `upstream`의 매개인가, 대리일 뿐인가?
    `upstream`은 더 앞 공정 단계여야 함: 검정이 대칭이라 방향은
    스스로 정하지 못함."""
    d = df[[upstream, proximate, outcome]].dropna()
    r_link, p_link = stats.pearsonr(d[upstream], d[proximate])
    out = {"n": len(d), "r(upstream, proximate)": round(float(r_link), 3)}
    if p_link >= alpha:
        return "unrelated", out          # upstream이 proximate를 움직이지 않음
    if abs(r_link) >= inseparable_r:
        return "inseparable", out        # 개입으로만 둘을 분리할 수 있음
    r_p, p_p = partial_corr(d[proximate], d[outcome], d[upstream])
    r_u, p_u = partial_corr(d[upstream], d[outcome], d[proximate])
    out |= {"r(proximate, outcome | upstream)": round(r_p, 3), "p_proximate": p_p,
            "r(upstream, outcome | proximate)": round(r_u, 3), "p_upstream": p_u}
    verdict = {
        (True, False): "mediator",       # upstream → proximate → outcome
        (False, True): "proxy",          # upstream → proximate, upstream → outcome
        (True, True): "partial",         # 두 경로가 모두 효과를 전달
        (False, False): "undetermined",  # 판단하기에 데이터가 부족
    }[(p_p < alpha, p_u < alpha)]
    return verdict, out


verdict, detail = mediator_or_proxy(lots, "powder_d50", "shrinkage", "ir_fail_rate")
```

세 가지를 주의해서 읽으세요:
- **방향은 1단계에서 옵니다.** `b → a → y`와 `a → b → y`는 같은
  흔적을 남기므로, 함수는 `upstream`이 정말 상류라고 믿고 계산합니다.
- **"유의하지 않음"은 "0"이 아닙니다.** 로트가 수십 개뿐이면 판정만
  보지 말고 부분 r 값을 읽으세요.
- **선형입니다.** 치우친 변수는 먼저 로그 변환하세요. 순위가 아니라
  Pearson을 쓰세요: 시뮬레이션에서 순위 기반 부분 상관은 α = 0.05에서
  "상류가 여전히 중요"라는 거짓 판정 비율을 7–8 %로 부풀렸고, Pearson은
  5 %를 지켰습니다.

판정 대신 직접·간접 효과의 크기가 필요하면 정식 매개 모델
(`statsmodels.stats.mediation.Mediation`)을 쓰세요.

**4. 후보는 많고 공정 지식은 얕을 때 — 계층을 준 인과 탐색.** PC
알고리즘(`causal-learn`)은 조건부 독립성으로 그래프를 학습합니다. 공정
순서를 계층(tier)으로 넣으면 뒤 → 앞 방향 간선을 그릴 수 없습니다.
계층이 없으면 사슬 `b – a – y`는 방향 없이 나옵니다. 데이터만으로는
방향을 정할 수 없기 때문입니다:

```python
from causallearn.search.ConstraintBased.PC import pc
from causallearn.utils.PCUtils.BackgroundKnowledge import BackgroundKnowledge
from causallearn.graph.GraphNode import GraphNode

# 라우팅의 변수별 공정 단계 번호; 결과 변수는 마지막
tiers = {"powder_d50": 0, "binder_ratio": 0, "press_density": 1,
         "shrinkage": 2, "ir_fail_rate": 3}
bk = BackgroundKnowledge()
for name, tier in tiers.items():
    bk.add_node_to_tier(GraphNode(name), tier)    # 뒤 → 앞 간선을 금지
cg = pc(lots[list(tiers)].dropna().to_numpy(), alpha=0.05, indep_test="fisherz",
        node_names=list(tiers), background_knowledge=bk, show_progress=False)
print([str(e) for e in cg.G.get_graph_edges()])    # 예: 'powder_d50 --> shrinkage'
```

제조 표본은 작고, PC는 간선을 쉽게 더하고 뺍니다. 로트 500개
시뮬레이션에서 PC는 참 간선의 방향을 모두 맞혔지만 거짓 간선도 하나
더했습니다. 그러니 1–2단계에서 추린 후보(많아야 15개 정도)에만 돌리고,
부트스트랩 재표본에서 다시 돌려 대부분에서 나온 간선만 남기세요. 같은
라이브러리의 FCI는 **측정되지 않은** 공통 원인을 공유할 수 있는 쌍도
표시합니다 — `b`를 아예 수집하지 않았을 때 유용합니다.

**5. 센서 시계열 — `b`가 `a`를 앞서는가?** 시차 교차상관이나 Granger
검정은 `b`의 과거가 `a`의 예측을 개선하는지 묻습니다. PCMCI
(`tigramite`)는 자기상관을 처리하면서 여러 시계열에 같은 일을 합니다:

```python
from statsmodels.tsa.stattools import grangercausalitytests

# 둘째 열 → 첫째 열: b가 a 예측에 도움이 되는가? 먼저 차분 —
# 공통 추세(장비 노화, 계절)가 가짜 선행을 만듭니다.
res = grangercausalitytests(ts[["a", "b"]].diff().dropna(), maxlag=6)
pvals = {lag: r[0]["ssr_ftest"][1] for lag, r in res.items()}
```

**6. 개입으로 확인.** `b`를 움직이고 `a`와 결과를 관찰합니다: `b`에
DOE를 하거나 자연 실험을 활용하세요. 자재 로트 교체나 `b`의 레시피
변경은 DiD(다음 절)에 바로 쓸 수 있는 처리입니다. 3단계의 매개·대리
판정은 이 단계나 DiD가 뒷받침하기 전까지 가설입니다.

## 이중차분법 (DiD) — pre/post 변화 이상의 핵심 도구

알려진 공정 변경이 시점 T에 일어났고 그것의 Y에 대한 인과 효과를
추정하고 싶다면, 다음을 비교합니다:
- 영향을 받은 그룹(처리)에 대한 Δ(post − pre)
- 영향을 받지 않은 그룹(대조)에 대한 Δ(post − pre)

```python
def diff_in_diff(df, time_col, group_col, outcome, change_time,
                 treated_value, control_value):
    """OLS 상호작용을 통한 닫힌 형태 DiD."""
    df = df.copy()
    df["post"]    = (df[time_col] >= change_time).astype(int)
    df["treated"] = (df[group_col] == treated_value).astype(int)
    # 그룹으로 SE 클러스터링: 반복된 단위별 관측치는 계열 상관을 가지므로
    # 일반 OLS SE는 분산을 과소평가하고 유의성을 부풀립니다
    # (Bertrand-Duflo-Mullainathan 2004). 처리가 변하는 단위로 클러스터링하세요.
    model = smf.ols(f"{outcome} ~ post + treated + post:treated", data=df).fit(
        cov_type="cluster", cov_kwds={"groups": df[group_col]})
    did_estimate = model.params["post:treated"]
    print(model.summary().tables[1])
    print(f"\nDiD estimate: {did_estimate:+.4f}  (95% CI: "
          f"[{model.conf_int().loc['post:treated',0]:.4f}, "
          f"{model.conf_int().loc['post:treated',1]:.4f}])")
    return model
```

DiD는 pre 기간의 **평행추세(parallel trends)**를 가정합니다 — 변화가
없었다면 처리군과 대조군이 함께 움직였을 것이라는 가정입니다. pre 기간을
플롯하는 것은 눈으로 하는 점검이고, 정식 검정은 **플라시보 / 사전추세
회귀**입니다 — 변화 *이전*의 시점 더미와 `treated`를 상호작용시켜 어느
것도 유의하지 않음을 확인하세요. 사전 기간 상호작용이 유의하면 추세가
이미 발산한 것이며 DiD는 무효입니다.

**클러스터 수 부족 주의:** 클러스터 SE는 *클러스터 수*에 대해 점근적입니다.
그룹이 ~40개 미만이면 신뢰할 수 없으므로 닫힌 형태 CI 대신 wild-cluster
부트스트랩(`wildboottest`)을 사용하세요.

## 성향 점수 매칭 — 무작위화되지 않은 관측 비교

DiD를 사용할 수 없을 때(깨끗한 pre/post가 없을 때), 처리 단위를 관측된
공변량에 대해 비슷한 대조 단위에 매칭합니다:

```python
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors

def propensity_match(df, treatment_col, outcome_col, covariates, caliper=0.2):
    """성향 점수의 LOGIT에 대해 1:1 최근접 이웃 매칭. ATT(처리군에 대한
    효과)를 반환합니다 — 1:1 매칭은 처리 단위를 유지하고 그와 닮은 대조
    단위를 찾으므로 모집단 ATE를 추정하지 *않습니다*. `caliper`는 logit-PS의
    SD 단위입니다(Austin 2011은 0.2를 권장)."""
    X = df[covariates].fillna(df[covariates].median())
    t = df[treatment_col].astype(int)
    ps = LogisticRegression(max_iter=1000).fit(X, t).predict_proba(X)[:, 1]
    # logit 스케일에서 매칭 — 원 확률은 0/1 근처에서 압축되므로 고정 확률
    # 캘리퍼는 꼬리에서 너무 느슨합니다.
    logit_ps = np.log(ps / (1 - ps))
    df = df.assign(logit_ps=logit_ps)
    cal = caliper * logit_ps.std()
    treated = df[df[treatment_col] == 1].copy()
    control = df[df[treatment_col] == 0].copy()
    nn = NearestNeighbors(n_neighbors=1).fit(control[["logit_ps"]].values)
    dist, idx = nn.kneighbors(treated[["logit_ps"]].values)
    keep = dist.ravel() < cal
    matched = pd.concat([treated.iloc[keep],
                         control.iloc[idx.ravel()[keep]]])
    att = (matched.loc[matched[treatment_col]==1, outcome_col].mean()
         - matched.loc[matched[treatment_col]==0, outcome_col].mean())

    # 균형 점검 — 신뢰성 게이트. 매칭 후 공변량별 |SMD| < 0.1이면 두 군이
    # 비교 가능; 그렇지 않으면 추정치는 여전히 교란되어 있습니다.
    mt = matched[matched[treatment_col]==1]; mc = matched[matched[treatment_col]==0]
    smd = ((mt[covariates].mean() - mc[covariates].mean()).abs()
           / df[covariates].std())
    print(f"Matched n: {keep.sum()} pairs (of {len(treated)} treated units)")
    print(f"ATT estimate: {att:+.4f}")
    print(f"Max post-match |SMD|: {smd.max():.3f}  (want < 0.10)")
    return matched, att, smd
```

## `dowhy` — 명시적 가정을 가진 원칙적 인과 추론

DAG가 비자명할 때(다중 교란변수, 도구, 매개체), `dowhy`를 사용하세요 —
가정을 명시적으로 적도록 강제하고, 각 가정 하에서 효과를 추정하며, 반박
검정을 실행합니다:

```python
from dowhy import CausalModel

model = CausalModel(
    data=df,
    treatment="recipe_change",                  # 의심되는 원인
    outcome="defect_rate",                      # 지표
    common_causes=["tool_uptime", "wafer_lot_age", "operator_shift"],
    # 선택사항: instruments, effect_modifiers, ...
)
model.view_model()                              # DAG 렌더링

# 인과 추정량 식별 (닫힌 형태 식)
identified = model.identify_effect(proceed_when_unidentifiable=False)
print(identified)

# 뒷문 조정 + 성향 점수로 추정
estimate = model.estimate_effect(
    identified,
    method_name="backdoor.propensity_score_matching",
    target_units="ate",
)
print(f"Causal effect estimate: {estimate.value:+.4f}")

# 반박: 추정치가 다음 도전을 견딜 수 있는가?
# 주의: 각 반박기는 통과 기준이 서로 다릅니다 — 하나의 규칙을 모두에 적용하지 마세요.
refute_random  = model.refute_estimate(identified, estimate, "random_common_cause")
refute_placebo = model.refute_estimate(identified, estimate, "placebo_treatment_refuter")
refute_subset  = model.refute_estimate(identified, estimate, "data_subset_refuter")
est = estimate.value
print("Refutation summary (new_effect vs. 통과 기준):")
print(f"  Random common cause:  new = {refute_random.new_effect:+.4f}   (강건 ≈ {est:+.4f})")
print(f"  Placebo treatment:    new = {refute_placebo.new_effect:+.4f}   (강건 ≈  0.0000)")
print(f"  Data subset:          new = {refute_subset.new_effect:+.4f}   (강건 ≈ {est:+.4f})")
```

강건한 인과 추정치는 각 반박기에 대해 다르게 행동하므로, "그대로
유지된다"는 단일 규칙은 틀립니다:

- **무작위 공통원인**과 **데이터 부분집합**은 `new_effect`가 원래 추정치
  ≈ 값으로 유지되어야 합니다 — 무관한 교란변수를 추가하거나 무작위
  부분집합을 제거해도 진짜 효과는 움직이지 않아야 합니다.
- **플라시보 처리**는 처리를 무작위 변수로 대체하므로 `new_effect`가
  ≈ **0**으로 붕괴되어야 합니다 — 가짜 원인은 효과가 없습니다. 플라시보가
  원래 효과를 *재현*한다면, 추정치는 인과가 아니라 노이즈나 교란을
  포착하고 있는 것이며 **의심스럽습니다**.

추정치가 노이즈가 많을 때는 델타를 눈으로 보는 대신 각 반박기가 보고하는
`p_value`를 자체 귀무가설에 대해 사용하세요.

## § 4.5: 발생 원인 vs 유출 원인

모든 결함에는 **두 개의 원인**이 있고, D7 예방 조치 단계는 둘 다
필요합니다.

- **발생 원인 (occurrence cause)** — *왜 발생했는가?* 결함을 만들어낸
  물리 / 공정 사슬. 이를 되돌리는 것이 D6 시정 조치입니다.
- **유출 원인 (escape cause)** — *왜 감지가 임팩트 전에 잡지 못했는가?*
  결함이 빠져나가게 한 모니터링 / SPC / 감사 공백. 정통 8D에서 유출
  지점은 D4에서 *식별*되고, 그 구체적 수정은 D6에서 이뤄질 수 있으며,
  D7은 더 넓은 시스템적 예방 — 관리 계획 / FMEA 업데이트와 자매 라인·
  제품으로의 **수평 전개(read-across)** 입니다.

**발생 원인만 보고하는 것** — 가장 흔한 D4 실패 — 은 유출을 열어두어
발생 메커니즘이 다시 촉발되는 다음 번에 같은 결함이 재발하도록
만듭니다. "해결됨" 이후에도 같은 이상이 분기마다 재발하는 이유입니다.

**두 질문 프로토콜:** 통계적으로 검증하는 모든 발생 후보에 대해 두 번째
질문을 하세요:

> "그리고 어떤 모니터 / SPC 규칙 / 감사가 임팩트 전에 이것을 잡았어야
> *하는가* — 그리고 왜 잡지 못했는가?"

답이 유출 원인입니다. 다음 중 하나일 수 있습니다:
- 이 신호에 모니터가 존재하지 않았음 (이동된 센서에 SPC 추가)
- 모니터는 있었지만 민감도가 낮았음 (Shewhart X-bar가 sub-3σ 드리프트를
  놓침 → EWMA로 전환 — `root-cause-analysis.md` § 2 참조)
- 모니터는 있었지만 알람 임계값이 잘못됨 (재보정)
- 수동 감사를 건너뜀 (자동화)

**작동 예시 (SECOM 스타일):**
- 발생: 2008-08-21의 레시피 v3.2 배포가 s406 클러스터를 +4.5σ 이동
  → 결함률 4.8% → 14.0%. D6 조치: 레시피 롤백.
- 유출: s406에 기존 SPC는 Shewhart X-bar였는데, 레시피 v3.2가 유도한
  종류의 sub-3σ 지속 드리프트에 둔감. D7 조치: s406 차트를 EWMA
  (λ=0.2)로 전환, h=3.5σ에서 알람.

**보고 통합.** Tier 2 보고서 (`rca-reporting.md` § 7)는 후보 원인 표에
**발생 증거**와 **유출 증거** 별도 열을 가져야 합니다. 발생 증거는
있는데 유출 열이 없는 후보는 D7 공백이 분석되지 않았다는 신호입니다 —
D4로 되돌리세요.

**FMEA로 루프를 닫으세요.** 발생/유출 분리는 곧 pFMEA 업데이트의
입력입니다 — 분석을 보고서에 방치하지 마세요. 검증된 발생 원인은 그
실패 모드의 **발생도(Occurrence, O)** 등급을, 유출 원인은 **검출도
(Detection, D)** 등급을 갱신합니다(EWMA 차트를 추가했으면 개선, 아무것도
없었으면 악화). **RPN = S × O × D**(심각도 불변)를 재계산하고 D6/D7
조치 후 떨어졌는지 확인하세요 — RPN을 움직이지 않는 시정 조치는 리스크를
다루지 않은 것입니다. 이것이 감사자가 찾는 D7 산출물이며 이미 한 작업에서
자연히 나옵니다.

## DOE / ANOVA — 계획된 실험

팀이 실제 실험을 수행했을 때(2k 완전요인, 부분요인, Plackett-Burman),
`statsmodels`로 ANOVA를 사용하세요:

```python
import statsmodels.formula.api as smf
import statsmodels.api as sm
from statsmodels.stats.multicomp import pairwise_tukeyhsd

# 상호작용 포함 이원 ANOVA
model = smf.ols("yield ~ C(tool) * C(recipe)", data=df).fit()
print(sm.stats.anova_lm(model, typ=2))      # Type-II SS

# 효과 크기: η² (eta-squared) 와 ω² (omega-squared, 덜 편향)
ss = sm.stats.anova_lm(model, typ=2)
ss["eta_sq"]   = ss["sum_sq"] / ss["sum_sq"].sum()
ss["omega_sq"] = ((ss["sum_sq"] - ss["df"] * model.mse_resid) /
                  (ss["sum_sq"].sum() + model.mse_resid))
print(ss.round(4))

# Tukey HSD 사후 검정: 어떤 수준 쌍이 다른가?
tukey = pairwise_tukeyhsd(df["yield"], df["tool"], alpha=0.05)
print(tukey.summary())
```

**통계적 유의성 ≠ 실용적 유의성.** η² < 0.01은 "이 요인이 분산의 1%
미만을 설명한다"는 의미입니다 — p < 0.0001이라도 효과가 무관할 수
있습니다. 항상 효과 크기를 p-값과 함께 보고하세요.
