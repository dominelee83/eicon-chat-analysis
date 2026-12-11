/* Glossary for the e-ICON deck: statistical and method terms become clickable.
   Definitions follow the wording of the analysis report (v2 sections 2 and 3). No analysis values are computed here. */
(function(){
  var T={
    hedges:{ko:'Hedges g',en:'표준화 효과크기',
      def:'두 집단의 평균 차이를 합동 표준편차로 나눈 값(Cohen d)에 소표본 보정 계수를 곱한 효과크기입니다. 단위가 다른 지표끼리도 차이의 크기를 견줄 수 있습니다. 관례로 0.2는 작은, 0.5는 중간, 0.8 이상은 큰 차이로 읽습니다.',
      here:'결선 4팀과 비결선 6팀의 평균 차이에 씁니다. 양수면 결선팀 값이 더 큽니다. 보정 계수는 1 − 3/(4(n₁+n₂) − 9)이고, 10팀뿐이라 g가 커도 추정은 불안정합니다.'},
    effect:{ko:'효과크기',en:'effect size',
      def:'차이나 관계가 얼마나 큰지를 표본 크기와 분리해서 나타내는 값입니다. p 값이 "우연으로 보기 어려운가"를 말한다면 효과크기는 "얼마나 큰가"를 말합니다.',
      here:'집단 비교의 효과크기는 소표본용인 Hedges g로 보고하고, 항상 두 가지 p와 함께 제시합니다.'},
    pval:{ko:'p 값',en:'p-value',
      def:'실제로는 차이가 없다고 가정했을 때, 관측한 만큼 또는 그보다 극단적인 결과가 나올 확률입니다. 작을수록 우연만으로 설명하기 어렵다는 뜻이며, 효과가 크다는 뜻도 가설이 참일 확률도 아닙니다.',
      here:'모든 p는 순열로 구한 양측 값입니다. 팀 단위 p(배치 210가지)와 멘토 그룹 블록 p(120가지)를 나란히 보고합니다.'},
    perm:{ko:'순열 검정',en:'permutation test',
      def:'집단 레이블을 다시 배정해 가며 통계량의 분포를 직접 만들고, 관측값이 그 분포에서 얼마나 극단적인지로 p를 구하는 검정입니다. 정규분포 같은 가정이 필요 없어 작은 표본에 적합합니다. 가능한 배정을 전부 세면 정확 순열 검정이라고 합니다.',
      here:'결선 비교는 10팀 중 4팀을 고르는 210가지 배치 전체에서 평균 차이를 계산합니다(팀 단위 p). 배치 수가 적어 p는 1/210보다 작아질 수 없습니다. 기준선 z를 만들 때는 레이블을 200번(민감도 분석은 100번) 무작위로 섞습니다.'},
    block:{ko:'블록 순열',en:'제한 순열, restricted permutation',
      def:'관측 단위들이 서로 독립이 아니라 묶음(블록)을 이룰 때, 그 구조를 깨지 않는 배정만 허용하는 순열 검정입니다. 독립이 아닌 자료를 독립인 것처럼 다뤄 p가 지나치게 작아지는 것을 막습니다.',
      here:'고등부 10팀은 멘토를 두 팀씩 공유합니다. 결선팀이 멘토 그룹별로 2·1·1·0·0으로 나뉜 형태를 유지하는 120가지 배치만 써서 블록 p를 구합니다. 블록 p는 팀 단위 p보다 조금씩 큽니다.'},
    bh:{ko:'BH 보정과 q 값',en:'Benjamini–Hochberg, FDR',
      def:'여러 지표를 한꺼번에 검정하면 우연히 유의해 보이는 것이 늘어납니다. BH 보정은 유의하다고 판정한 것들 가운데 거짓 발견이 차지하는 기대 비율(FDR)을 통제합니다. q 값은 이렇게 보정한 p입니다.',
      here:'사전 지정 주지표 5개 안에서, 탐색 지표 18개 안에서 따로 적용하고, 팀 단위 p와 블록 p 각각에 적용합니다. 주지표의 최소 q는 .21입니다.'},
    sig:{ko:'통계적 유의성',en:'statistical significance',
      def:'p(또는 보정한 q)가 미리 정한 기준, 보통 .05보다 작을 때 "유의하다"고 말합니다. 유의하지 않다는 것은 차이가 없다는 증명이 아니라, 이 자료로는 우연과 구별하지 못했다는 뜻입니다.',
      here:'BH 보정 후 .05 아래에 남는 지표는 없습니다. 그래서 모든 결과를 확증이 아닌 가설 생성용으로 읽습니다.'},
    zscore:{ko:'기준선 z',en:'z-score against a null baseline',
      def:'관측값이 기준선 분포의 평균에서 표준편차 몇 개만큼 떨어져 있는지를 나타냅니다. z = (관측 − 순열 평균) / 순열 표준편차. 절댓값이 2를 넘으면 기준선에서 드문 값입니다.',
      here:'drift z는 단계 레이블을, 수렴 z는 학생 화자 레이블을 200번 섞은 분포와 비교합니다. 팀 비교에는 셀별 z의 팀 평균을 씁니다.'},
    baseline:{ko:'영 기준선',en:'null baseline',
      def:'"아무 구조가 없다면" 지표가 어떤 값을 가질지 보여 주는 비교 기준입니다. 레이블을 무작위로 섞어서 만듭니다. 원값이 커 보여도 기준선과 비슷하면 의미를 부여하기 어렵습니다.',
      here:'drift에는 두 가지 단계 섞기 기준선(팀 전체 섞기, 인접 두 단계 풀링), 수렴에는 화자 섞기 기준선, 정렬에는 무작위 발화 쌍을 쓴 대리 기준선을 둡니다.'},
    base_a:{ko:'팀 전체 섞기',en:'drift 기준선 (a)',
      def:'한 팀의 모든 발화에 단계 레이블을 무작위로 다시 붙여 만드는 기준선입니다. "그 전이가 팀 안의 무작위 묶음 차이보다 큰가"를 묻는 엄격한 기준입니다.',
      here:'분석 가능한 49셀 중 15셀(31%)이 z > 2였고, P3→P4에서는 11팀 중 8팀이 넘었습니다. 결선 비교의 주지표 drift z는 이 정의를 씁니다.'},
    base_b:{ko:'인접 두 단계 풀링',en:'drift 기준선 (b)',
      def:'비교하는 두 단계의 발화만 모아 그 안에서 단계 레이블을 섞는 기준선입니다. "두 단계가 조금이라도 다른가"를 묻는 느슨한 기준입니다.',
      here:'49셀 중 38셀(78%)이 z > 2였습니다. v1은 이 정의만 써서 초과 비율을 높게 보고했고, v2에서 두 정의를 모두 보고하도록 고쳤습니다.'},
    base_spk:{ko:'화자 섞기',en:'speaker-shuffle baseline',
      def:'한 팀의 한 단계 안에서 발화는 그대로 두고 학생 화자 레이블만 섞는 기준선입니다. 학생마다 말하는 내용에 차이가 없다면 수렴도가 어떤 값일지를 보여 줍니다.',
      here:'200번 섞은 분포와 비교했습니다. 39칸 중 10칸이 분포의 하한(2.5%)보다 낮았고 상한을 넘은 칸은 없었습니다.'},
    drift:{ko:'drift',en:'의미 이동',
      def:'인접한 두 단계 사이에 팀 담화의 의미 중심이 얼마나 옮겨 갔는지를 재는 값입니다. drift = 1 − cos(인접 단계 centroid). 클수록 두 단계에서 나눈 이야기의 내용이 다릅니다.',
      here:'원값 히트맵은 3단위 이상, 기준선 z는 양쪽 단계 모두 5단위 이상인 셀만 씁니다. 원값은 발화 수와 개인차가 섞여 있어 기준선과 함께 읽습니다.'},
    centroid:{ko:'centroid',en:'의미 중심',
      def:'한 묶음에 속한 발화 임베딩을 평균한 뒤 길이를 1로 맞춘 벡터입니다. 그 묶음이 평균적으로 어떤 내용을 말했는지를 한 점으로 요약합니다.',
      here:'팀×단계, 역할(학생·멘토), 학생 개인 단위로 구해 drift, 학생–멘토 거리, 수렴도를 계산합니다.'},
    cosine:{ko:'코사인 유사도',en:'cosine similarity',
      def:'두 벡터의 방향이 얼마나 같은지를 −1에서 1 사이로 나타냅니다. 1 − cos는 거리로 쓰며, 클수록 의미가 멉니다.',
      here:'모든 코사인은 평균 중심화한 공간에서 계산합니다. 그래서 음수가 나올 수 있고 거리가 1을 넘을 수 있습니다.'},
    embedding:{ko:'문장 임베딩',en:'sentence embedding',
      def:'문장을 의미가 비슷할수록 서로 가까운 고차원 벡터로 바꾼 것입니다. 표현이 달라도 뜻이 비슷하면 가깝게 놓입니다.',
      here:'사전학습 다국어 모델 multilingual-e5-base로 발화 단위를 임베딩했습니다. 민감도 확인용으로 MiniLM 모델도 실행했습니다.'},
    diachronic:{ko:'통시적 임베딩',en:'diachronic embeddings',
      def:'시간 구간별 임베딩을 비교해 의미가 어떻게 옮겨 가는지 추적하는 방법입니다.',
      here:'말뭉치가 작아서 단계마다 모델을 다시 학습하지 않고, 사전학습 문장 임베딩의 단계별 centroid를 비교합니다.'},
    centering:{ko:'평균 중심화',en:'mean centering',
      def:'모든 임베딩에서 전체 평균 벡터를 빼는 처리입니다. 모든 문장에 공통으로 깔린 성분을 없애 문장 사이의 차이가 드러나게 합니다.',
      here:'중심화 전에는 무작위 두 발화의 평균 코사인이 0.796이었고, 중심화 후 −0.007이 되었습니다.'},
    aniso:{ko:'비등방성',en:'anisotropy',
      def:'임베딩이 공간에 고르게 퍼지지 않고 한쪽 방향으로 몰리는 성질입니다. 이 때문에 관계없는 문장끼리도 코사인이 높게 나옵니다.',
      here:'무작위 두 발화의 평균 코사인이 0.796으로 높았던 원인이며, 평균 중심화로 완화했습니다.'},
    l2:{ko:'L2 정규화',en:'L2 normalization',
      def:'벡터의 길이를 1로 맞추는 처리입니다. 길이를 맞추면 두 벡터의 내적이 곧 코사인 유사도가 됩니다.',
      here:'임베딩 직후 적용하고, 그 뒤에 평균 중심화를 합니다.'},
    conv:{ko:'의미 수렴도',en:'semantic convergence',
      def:'같은 기간에 말한 학생들의 개인 centroid 사이 평균 pairwise 코사인입니다. 높을수록 학생들이 서로 비슷한 내용을 말했다는 뜻입니다.',
      here:'수렴 z는 화자 섞기 분포와 비교한 값이며, 그 단계에 3단위 이상 말한 학생이 2명 이상인 셀만 씁니다. 29셀 중 9셀이 z < −2였고 z > 2는 없었습니다.'},
    kconv:{ko:'지식 수렴',en:'knowledge convergence',
      def:'협력학습에서 구성원들이 공유된 이해를 함께 만들어 가는 과정을 가리키는 CSCL 개념입니다.',
      here:'직접 잴 수 없으므로 학생 간 의미 수렴도와 학생 어휘 겹침(Jaccard)으로 근사해 살펴봅니다.'},
    align:{ko:'정렬',en:'linguistic alignment',
      def:'대화하면서 상대의 표현에 맞춰 가는 현상입니다. 어휘, 구문, 의미 수준에서 각각 잴 수 있습니다.',
      here:'인접한 발화 쌍의 유사도에서 무작위 쌍(대리 기준선)의 유사도를 뺀 "우연 이상의 정렬"을 의미와 어휘 수준에서 계산했습니다. 구문 정렬은 다음 단계 과제입니다.'},
    recip:{ko:'상호성',en:'reciprocity',
      def:'방향이 있는 네트워크에서 A가 B에게 응답했을 때 B도 A에게 응답한 연결의 비율입니다. 1에 가까울수록 서로 주고받는 대화입니다.',
      here:'30분 이내 화자 교대를 응답으로 본 네트워크에서 결과 공지 전 자료로 계산합니다. 처리 방식에 따라 p가 .029–.095로 흔들려 탐색 지표로 둡니다.'},
    network:{ko:'응답 네트워크',en:'reply-adjacency network',
      def:'화자를 점으로, 누가 누구에게 응답했는지를 화살표로 나타낸 방향 그래프입니다.',
      here:'실제 답장 표시가 아니라 30분 이내의 화자 교대를 응답으로 근사했습니다. 밀도, 상호성, 중심화, 학생↔학생 비중을 계산합니다.'},
    central:{ko:'중심화',en:'degree centralization',
      def:'연결이 한 사람에게 얼마나 몰려 있는지를 0에서 1 사이로 나타냅니다. 1이면 한 사람이 모두와 이어진 별 모양입니다.',
      here:'연결 수(degree) 기준으로 계산했습니다. H2는 0.70으로 멘토가 허브인 구조에 가깝습니다.'},
    rho:{ko:'Spearman ρ',en:'순위 상관',
      def:'두 변수의 순위 사이 상관으로 −1에서 1 사이 값입니다. 직선 관계가 아니어도 한쪽이 커질 때 다른 쪽이 따라 커지는지를 봅니다.',
      here:'수상 등급(1등 3점, 2등 2점, 3등 1점, 비수상 0점)과 각 지표의 관계, 그리고 조건을 바꿨을 때 팀 순위가 유지되는지를 볼 때 씁니다.'},
    ci95:{ko:'95% 구간',en:'기준선 분포의 2.5%–97.5%',
      def:'무작위로 섞어 만든 기준선 분포의 가운데 95%가 들어가는 범위입니다. 관측값이 이 범위 밖이면 기준선에서 드물게 나오는 값입니다.',
      here:'화자 섞기 분포의 2.5%와 97.5% 지점입니다. 하한 아래면 학생들이 우연보다 서로 덜 비슷하게 말했다는 뜻입니다.'},
    ci:{ko:'신뢰구간',en:'confidence interval',
      def:'추정값이 얼마나 불확실한지를 범위로 나타낸 것입니다. 표본이 작을수록 넓어집니다.',
      here:'Hedges g의 신뢰구간은 아직 보고하지 않았습니다. 10팀뿐이라 매우 넓을 것으로 보고 효과크기를 조심해서 읽습니다.'},
    sens:{ko:'민감도 분석',en:'sensitivity analysis',
      def:'자료 처리나 모델 같은 분석상의 선택을 바꿔도 결론이 유지되는지 확인하는 분석입니다.',
      here:'기본, H1_S5를 교사로, 붙여넣은 로그 포함, 링크 전용 메시지 제외, 인사·맞장구 제거, MiniLM 모델, 영어 발화만의 7개 조건에서 효과크기와 p를 다시 계산했습니다.'},
    power:{ko:'검정력',en:'statistical power',
      def:'실제로 차이가 있을 때 검정이 그것을 찾아낼 확률입니다. 표본이 작으면 낮아져서, 실제 차이가 있어도 유의하게 나오지 않기 쉽습니다.',
      here:'비교 대상이 10팀이고 가능한 배치가 210가지(블록 120가지)뿐이라 검정력이 매우 낮습니다.'},
    primary:{ko:'주지표와 탐색 지표',en:'primary and exploratory measures',
      def:'결과를 보기 전에 미리 정한 소수의 지표가 주지표이고, 나머지가 탐색 지표입니다. 지표를 많이 본 뒤 눈에 띄는 것만 고르는 문제를 줄이려는 구분입니다.',
      here:'주지표는 학생 1인당 발화 단위, 소표본 보정 학생 Gini, 멘토 비중, drift z, 수렴 z의 5개입니다. 상호성을 포함한 나머지 18개는 탐색 지표입니다.'},
    explor:{ko:'탐색적 분석',en:'exploratory analysis',
      def:'가설을 확증하려는 분석이 아니라, 자료에서 패턴을 찾아 다음 연구의 가설을 만드는 분석입니다.',
      here:'모든 결과는 탐색적이며 예측이나 인과를 말하지 않습니다.'},
    gini:{ko:'Gini 계수',en:'Gini coefficient',
      def:'몫이 얼마나 한쪽으로 쏠려 있는지를 나타내는 값입니다. 0이면 모두가 똑같이 나눠 가진 것이고, 1에 가까울수록 한 사람에게 몰린 것입니다.',
      here:'한 팀 안에서 학생별 발화 단위 수가 얼마나 쏠려 있는지를 잽니다. 보정하지 않은 값을 원 Gini라고 부릅니다.'},
    gini_excess:{ko:'소표본 보정 Gini',en:'균등 참여 기준선 차감',
      def:'관측 Gini에서, 같은 수의 발화를 학생들이 똑같은 확률로 나눠 말했을 때 기대되는 Gini를 뺀 값입니다. 발화가 적으면 성향이 같아도 우연한 횟수 차이로 Gini가 커지는데, 그 몫을 덜어 냅니다. 0보다 크면 우연 이상의 쏠림입니다.',
      here:'기대 Gini는 모의실험 1,000회로 구합니다. 편향 보정이 아니라 기준선 차감이며, 이 처리 후 결선·비결선 차이는 g −1.37에서 −0.65로 줄었습니다.'},
    sim:{ko:'모의실험',en:'Monte Carlo simulation',
      def:'난수로 가상의 자료를 여러 번 만들어 기대값이나 분포를 구하는 방법입니다.',
      here:'소표본 보정 Gini의 기대값을 구할 때 균등 확률 배분을 1,000회 반복했습니다.'},
    sd:{ko:'표준편차',en:'SD, standard deviation',
      def:'값들이 평균에서 평균적으로 얼마나 떨어져 있는지를 나타냅니다.',
      here:'기준선 z의 분모로 순열 분포의 표준편차를 씁니다.'},
    ddiv:{ko:'담화 다양성',en:'discursive diversity',
      def:'구성원 centroid 사이의 평균 pairwise 코사인 거리입니다(Lix et al., 2022). 클수록 구성원들이 서로 다른 내용을 말합니다.',
      here:'아이디어 단계(P1–P2)와 실행 단계(P3–P4)를 비교하는 데 썼습니다.'},
    topic:{ko:'토픽',en:'topic clustering',
      def:'비슷한 발화를 군집으로 묶어 어떤 주제가 오갔는지 살피는 방법입니다.',
      here:'KMeans로 10개(k = 10) 군집을 만들고 대표 단어를 자동 추출했습니다. k = 10은 해석 편의를 위한 값이라 결과가 이 선택에 따라 달라집니다.'},
    kappa:{ko:'Cohen κ',en:'평정자 간 일치도',
      def:'두 사람이 같은 자료를 따로 분류했을 때의 일치 정도에서 우연히 일치할 몫을 뺀 값입니다. 1이면 완전 일치, 0이면 우연 수준입니다.',
      here:'다음 단계에서 두 명이 223단위를 코딩한 뒤 보고할 예정입니다.'},
    strat:{ko:'층화 표본',en:'stratified sample',
      def:'모집단을 몇 개의 층으로 나누고 층마다 표본을 뽑는 방법입니다. 특정 층이 빠지거나 지나치게 많이 뽑히는 것을 막습니다.',
      here:'사람 질적 코딩용으로 223단위의 표본 틀을 만들어 두었습니다.'},
    lsa:{ko:'LSA',en:'latent semantic analysis',
      def:'단어와 문서의 동시 출현 행렬을 축약해 의미 공간을 만드는 고전적 방법입니다. 사전학습 모델과 달리 주어진 말뭉치만으로 공간을 만듭니다.',
      here:'대안으로 검토했으나, 불용어 설정만 바꿔도 팀 순위 상관이 0.72였고 e5와의 상관은 0.32 이하여서 e5 문장 임베딩을 유지했습니다.'}
  };
  /* text patterns, most specific first; no capturing groups */
  var A='(?<![A-Za-z])',Z='(?![A-Za-z])';
  var P=[
    ['소표본 보정(?: 학생)? Gini|보정 Gini|균등 참여 기준선','gini_excess'],
    ['원 Gini|Gini','gini'],
    ['Hedges g','hedges'],
    ['멘토 그룹 블록 순열|블록 순열|제한 순열|블록 p|교환 가능한 블록','block'],
    ['팀 단위 정확 순열|정확 순열|순열 검정|팀 단위 p|팀 p','perm'],
    ['BH 보정|BH q|'+A+'BH'+Z,'bh'],
    ['팀 전체 섞기','base_a'],['인접 두 단계 풀링','base_b'],['화자 섞기','base_spk'],
    ['영 기준선|기준선','baseline'],
    ['효과크기','effect'],
    ['통시적 임베딩','diachronic'],['문장 임베딩|임베딩','embedding'],
    ['centroid|의미 중심','centroid'],
    ['평균 중심화|중심화 공간|중심화 후','centering'],
    ['(?<=H2 )중심화','central'],
    ['비등방성','aniso'],['L2 정규화','l2'],
    ['코사인|1 − cos|'+A+'cos'+Z,'cosine'],
    ['지식 수렴','kconv'],
    ['의미 수렴|pairwise 수렴|수렴도|수렴','conv'],
    ['언어 정렬|의미 정렬|어휘 정렬|구문 정렬|다층 정렬|정렬','align'],
    ['상호성','recip'],['응답 네트워크|화자 교대 네트워크','network'],
    ['수상 등급 ρ|순위 상관|ρ','rho'],
    ['95% 구간','ci95'],['신뢰구간','ci'],
    ['민감도 분석|민감도','sens'],['검정력','power'],
    ['사전 지정 주지표|주지표|탐색 지표','primary'],['탐색적','explor'],
    ['모의실험','sim'],['담화 다양성','ddiv'],['토픽','topic'],['층화 표본','strat'],
    ['κ','kappa'],[A+'LSA'+Z,'lsa'],[A+'SD'+Z,'sd'],
    ['유의한|유의 아님','sig'],
    ['drift','drift'],
    ['순열','perm'],
    [A+'z'+Z,'zscore'],[A+'g'+Z,'hedges'],[A+'q'+Z,'bh'],[A+'p'+Z,'pval']
  ];
  var RX;try{RX=new RegExp(P.map(function(p){return '('+p[0]+')'}).join('|'),'g');}catch(e){return;}
  var SKIP='h1,h2,.kicker,.src,.num,a,button,svg,code,.refs,script,style,.term,.tip,.ctl,.big,label,input,.chips';
  var obs=null,pend=[],raf=0,pop=null,sheet=null,openBtn=null,closedAt=0;

  function annotate(slide){
    var used={};[].forEach.call(slide.querySelectorAll('.term'),function(b){used[b.dataset.term]=1});
    var w=document.createTreeWalker(slide,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
      if(!n.nodeValue||!n.nodeValue.trim())return NodeFilter.FILTER_REJECT;
      return n.parentElement&&n.parentElement.closest(SKIP)?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT;}});
    var nodes=[],n;while((n=w.nextNode()))nodes.push(n);
    nodes.forEach(function(node){
      var text=node.nodeValue,m,last=0,frag=null;RX.lastIndex=0;
      while((m=RX.exec(text))){
        var id=null;for(var i=1;i<m.length;i++)if(m[i]!==undefined){id=P[i-1][1];break;}
        if(!id||used[id])continue;used[id]=1;
        if(!frag)frag=document.createDocumentFragment();
        if(m.index>last)frag.appendChild(document.createTextNode(text.slice(last,m.index)));
        var b=document.createElement('button');b.type='button';b.className='term';b.dataset.term=id;b.textContent=m[0];
        b.setAttribute('aria-haspopup','dialog');b.title='용어 설명 보기';frag.appendChild(b);last=m.index+m[0].length;
      }
      if(frag){if(last<text.length)frag.appendChild(document.createTextNode(text.slice(last)));node.parentNode.replaceChild(frag,node);}
    });
  }
  function flush(){raf=0;var list=pend;pend=[];if(obs)obs.disconnect();
    list.forEach(function(s){try{annotate(s)}catch(e){console.error(e)}});watch();}
  function watch(){if(obs)obs.observe(document.getElementById('deck'),{childList:true,subtree:true,characterData:true});}

  function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;');}
  function closePop(){if(pop&&pop.classList.contains('open')){pop.classList.remove('open');if(openBtn)openBtn.classList.remove('open');openBtn=null;closedAt=Date.now();}}
  function showPop(btn){
    var t=T[btn.dataset.term];if(!t)return;
    if(openBtn===btn){closePop();return;}
    if(openBtn)openBtn.classList.remove('open');openBtn=btn;btn.classList.add('open');
    pop.innerHTML='<h5>'+esc(t.ko)+'<span>'+esc(t.en)+'</span></h5><p>'+esc(t.def)+'</p><p class="here">'+esc(t.here)+'</p><button type="button" class="more">용어 전체 보기</button>';
    pop.querySelector('.more').addEventListener('click',function(){var id=btn.dataset.term;closePop();openSheet(id);});
    pop.classList.remove('up');pop.style.left='0px';pop.style.top='0px';
    var r=btn.getBoundingClientRect(),pw=pop.offsetWidth,ph=pop.offsetHeight,m=12;
    var x=Math.max(m,Math.min(innerWidth-pw-m,r.left+r.width/2-pw/2)),y=r.bottom+10;
    if(y+ph>innerHeight-m&&r.top-10-ph>m){y=r.top-10-ph;pop.classList.add('up');}
    pop.style.left=x+'px';pop.style.top=Math.max(m,y)+'px';pop.style.setProperty('--ox',(r.left+r.width/2-x)+'px');
    pop.classList.add('open');
  }
  function buildSheet(){
    sheet=document.createElement('aside');sheet.id='sheet';sheet.setAttribute('aria-label','용어 설명');
    sheet.innerHTML='<div class="sheet-h"><b>용어 설명</b><button type="button" class="sheet-x" aria-label="닫기">&times;</button></div><input class="sheet-q" type="search" placeholder="용어 찾기" aria-label="용어 찾기"><div class="sheet-l"></div>';
    document.body.appendChild(sheet);
    var list=sheet.querySelector('.sheet-l'),q=sheet.querySelector('.sheet-q');
    Object.keys(T).sort(function(a,b){return T[a].ko.localeCompare(T[b].ko,'ko')}).forEach(function(id){var t=T[id];
      var d=document.createElement('details');d.dataset.term=id;d.dataset.text=(t.ko+' '+t.en+' '+t.def).toLowerCase();
      d.innerHTML='<summary>'+esc(t.ko)+'<span>'+esc(t.en)+'</span></summary><p>'+esc(t.def)+'</p><p class="here"><b>이 분석에서는</b> '+esc(t.here)+'</p>';list.appendChild(d);});
    var none=document.createElement('div');none.className='none';none.textContent='찾는 용어가 없습니다.';none.hidden=true;list.appendChild(none);
    q.addEventListener('input',function(){var v=q.value.trim().toLowerCase(),k=0;
      [].forEach.call(list.querySelectorAll('details'),function(d){var on=!v||d.dataset.text.indexOf(v)>=0;d.hidden=!on;if(on)k++;});none.hidden=k>0;});
    sheet.querySelector('.sheet-x').addEventListener('click',closeSheet);
  }
  function openSheet(id){closePop();sheet.classList.add('open');
    if(id){var q=sheet.querySelector('.sheet-q');q.value='';q.dispatchEvent(new Event('input'));
      [].forEach.call(sheet.querySelectorAll('details'),function(d){d.open=d.dataset.term===id;if(d.open)setTimeout(function(){d.scrollIntoView({block:'start',behavior:'smooth'})},60);});}}
  function closeSheet(){if(sheet)sheet.classList.remove('open');}

  window.EICON_GLOSSARY={
    init:function(){
      pop=document.createElement('div');pop.className='pop';pop.setAttribute('role','dialog');document.body.appendChild(pop);
      buildSheet();
      [].forEach.call(document.querySelectorAll('.slide'),function(s){try{annotate(s)}catch(e){console.error(e)}});
      if(window.MutationObserver){obs=new MutationObserver(function(ms){ms.forEach(function(m){
          var el=m.target.nodeType===1?m.target:m.target.parentElement;if(!el||el.closest('.big,svg,.ctl'))return;
          var s=el.closest('.slide');if(s&&pend.indexOf(s)<0)pend.push(s);});
        if(pend.length&&!raf)raf=requestAnimationFrame(flush);});watch();}
      document.addEventListener('click',function(e){
        var b=e.target.closest&&e.target.closest('.term');
        if(b){e.preventDefault();e.stopPropagation();showPop(b);return;}
        if(pop.classList.contains('open')&&!e.target.closest('.pop'))closePop();
        if(sheet.classList.contains('open')&&!e.target.closest('#sheet,#topbar')){closeSheet();closedAt=Date.now();}
      },true);
      window.addEventListener('resize',closePop);
    },
    sheet:function(){if(sheet.classList.contains('open'))closeSheet();else openSheet();},
    close:function(){closePop();closeSheet();},closePop:closePop,
    isOpen:function(){return !!(pop&&pop.classList.contains('open'))||!!(sheet&&sheet.classList.contains('open'));},
    justClosed:function(){return Date.now()-closedAt<250;}
  };
})();
