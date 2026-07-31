# Phase 5 평가 리포트 (예비 라벨링 100건 기준)

- 표본 수: 100 (True기사 70 + False기사 30)
- gold 라벨 분포: {'검증가능': 56, '검증불가': 27, '보류': 17}
- 예측 라벨 분포: {'검증불가': 66, '검증가능': 33, '보류': 1}

## 혼동행렬 (행=정답, 열=예측)

| gold\pred | 검증가능 | 검증불가 | 보류 |
|---|---|---|---|
| 검증가능 | 21 | 34 | 1 |
| 검증불가 | 6 | 21 | 0 |
| 보류 | 6 | 11 | 0 |

## 클래스별 Precision/Recall/F1

| 클래스 | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| 검증가능 | 21 | 12 | 35 | 0.6364 | 0.375 | 0.4719 |
| 검증불가 | 21 | 45 | 6 | 0.3182 | 0.7778 | 0.4516 |
| 보류 | 0 | 1 | 17 | 0.0 | 0.0 | 0.0 |

**정확도(Accuracy)**: 0.42
**Macro Precision/Recall/F1**: 0.3182 / 0.3843 / 0.3078

## 이진 축약 지표 (검증불가 vs 검증대상[가능+보류])

- Precision 0.8235 / Recall 0.3836 / F1 0.5234
- 혼동행렬: {'검증대상(가능+보류)': {'검증대상(가능+보류)': 28, '검증불가': 45}, '검증불가': {'검증대상(가능+보류)': 6, '검증불가': 21}}

## False(비경제·사건사고) 기사 그룹 오탐률

- False 그룹 표본: 30건, 이 중 gold=검증불가: 7건
- 오탐(gold=검증불가인데 예측=검증가능): 1건
- **오탐률: 0.1429**

## 정의 범위(scope) 분리 재분석

- FN 35건 중 문장에 숫자가 전혀 없는 경우: **23건** → 규칙의 설계 범위(수치 검증가능성)를 벗어난 것이지, 규칙의 결함이 아님
- FN 35건 중 숫자가 있는데 놓친 경우: **12건** → 진짜 규칙 개선 대상
- 범위 내(scope-in) 재계산 표본 수: 77
- 범위 내 Accuracy: 0.5455 / 범위 내 Macro F1: 0.4121

| 클래스 | Precision | Recall | F1 |
|---|---|---|---|
| 검증가능 | 0.6364 | 0.6364 | 0.6364 |
| 검증불가 | 0.4884 | 0.7778 | 0.6 |
| 보류 | 0.0 | 0.0 | 0.0 |

## False Negative 사례 (규칙이 놓친 검증가능 문장)

- `[A00382]` 1971년 이후 2년 연속 미국의 성장률이 한국보다 앞선 것은 이번이 처음이다.
  - 예측: 검증불가(no_match) / gold_note: 한미 성장률 시계열로 최초 여부 확인 가능
- `[A02266]` 작년 말... 1~10일 수출 5.4% 증가... 대미 수출도 3.9% 늘어 이달 1~10일 수출이 전년 동월 대비 5.4% 늘었다.
  - 예측: 보류(unit_quantity) / gold_note: 기간별 수출 증가율을 무역통계로 확인 가능
- `[A00937]` 과거 박근혜, 노무현 전 대통령 때는 변론 종결 약 2주 뒤 금요일에 선고가 내려졌다.
  - 예측: 검증불가(no_match) / gold_note: 과거 재판의 변론 종결일과 선고일 확인 가능
- `[A00248]` 변협 회장의 임기는 3년으로, 김 당선자의 임기는 다음 달 시작한다.
  - 예측: 검증불가(no_match) / gold_note: 회장 임기와 취임 시점을 규정·공식 일정으로 확인 가능
- `[A02414]` 현재는 세종팀에서 재정경제부·기획예산처·공정거래위원회 등을 출입하고 있습니다.
  - 예측: 검증불가(no_match) / gold_note: 기자의 현재 출입처를 인사·프로필로 확인 가능
- `[A01526]` 저서로 <합정과 망원 사이>, <차마 하지 못했던 말>이 있다.
  - 예측: 검증불가(no_match) / gold_note: 저서 목록을 출판 기록으로 확인 가능
- `[A02034]` #이재명 #더불어민주당 진념 변양균 김승현 기자 2016년 조선일보에 입사해 사회부 사건팀, 여론독자부, 미래기획부, 정치부 정당팀, 경제부 증권팀 등을 거쳤습니다.
  - 예측: 검증불가(no_match) / gold_note: 입사 연도와 부서 경력을 프로필로 확인 가능
- `[A02024]` 산업통상자원부 고위 관계자는 “체코 정부에 이어 법원까지 원전 계약에 문제가 없다는 것을 다시 확인했으니, 본계약 준비를 잘해 조속히 진행하겠다”고 말했다.
  - 예측: 검증불가(no_match) / gold_note: 체코 정부·법원 판단과 관계자 발언 확인 가능
- `[A01886]` 지난 2023년 장씨는 부동산 투기 목적으로 농지를 취득했다는 의혹으로 경찰 수사를 받았다.
  - 예측: 검증불가(no_match) / gold_note: 수사 착수 여부와 의혹 내용을 기록으로 확인 가능
- `[A01990]` 국회에서는 더불어민주당을 맡았습니다.
  - 예측: 검증불가(no_match) / gold_note: 기자의 국회 담당 정당을 프로필로 확인 가능
- `[A00534]` A양은 병원으로 이송됐으나 결국 숨졌다.
  - 예측: 검증불가(no_match) / gold_note: 이송 후 사망 사실을 사건 기록으로 확인 가능
- `[A01316]` 금융 당국과 은행, 보험, 카드 등 금융권을 취재하고 있습니다.
  - 예측: 검증불가(no_match) / gold_note: 기자의 취재 분야를 프로필로 확인 가능
- `[A00703]` 북한 선원들은 입항을 하지 못하는 데다가 휴대전화조차도 없어 원양어선에서 근무하는 동안 가족들과 연락을 하지 못하는 것으로 알려졌다.
  - 예측: 검증불가(no_match) / gold_note: 선원 통신·입항 제한 상황을 관련 자료로 확인 가능
- `[A01522]` 김씨에 대해선 “전반적인 사실관계는 인정하고 있는 점을 고려했다”며 “사기죄는 법리적 면에서, 일부 증거 위조 교사죄는 공모 여부에 있어서 각각 다툴 여지가 있고 방어권을 보장할 필요가 있는 점도 고려했다”고 밝혔다.
  - 예측: 검증불가(no_match) / gold_note: 법원 결정 사유와 피의자 태도를 결정문으로 확인 가능
- `[A01340]` 마지막 C단계에서는 독립된 검증팀이 각 회사의 컴퓨터 하드웨어에 대한 실질적인 검증에 들어간다.
  - 예측: 검증불가(no_match) / gold_note: 검증 절차의 C단계 내용을 문서로 확인 가능
- `[A00881]` 9일 조선일보 [왕개미연구소]가 10대(大) 그룹의 시가총액 변화에서 지금 한국 증시를 이끄는 주도주와 투자 힌트를 찾아봤다.
  - 예측: 검증불가(no_match) / gold_note: 특정 날짜 기사에서 분석을 수행했다는 사실 확인 가능
- `[A00738]` 자동차·반도체 등 우리 주요 수출 품목에 대한 관세가 예고되고, 미국 현지 투자 확대 요구가 거센 가운데 나서는 출장이다.
  - 예측: 검증불가(no_match) / gold_note: 관세 예고와 출장 목적을 공식 일정으로 확인 가능
- `[A02372]` 하지만 이재명 정부가 출범하면서 MG손보 노조의 목소리가 커졌고, 결국 노조는 더불어민주당 내 모임인 을지로위원회와 논의를 거친 끝에 이날 다시 매각에 나서기로 예보와 최종 합의했다.
  - 예측: 검증불가(no_match) / gold_note: 노조·위원회 논의와 매각 합의 여부 확인 가능
- `[A00313]` 변호인단은 25일 오후 이 같은 입장을 밝혔다.
  - 예측: 검증불가(no_match) / gold_note: 변호인단 발표 일시와 내용 확인 가능
- `[A02257]` 달러 보험은 보험료도 달러로 내고 보험금도 달러로 받는 상품이다.
  - 예측: 검증불가(no_match) / gold_note: 달러 보험의 납입·지급 통화 구조 확인 가능
- `[A00367]` 자동차 업체들은 올해 전기차 전환의 ‘마지막 퍼즐’로 꼽히는 대형 전기차, 그리고 부분변경을 거친 하이브리드와 내연차 모델을 출시한다.
  - 예측: 검증불가(no_match) / gold_note: 차종별 출시 계획을 업체 발표로 확인 가능
- `[A02042]` 이 대통령은 스스로 ‘실용주의자’를 표방하고 있습니다.
  - 예측: 검증불가(no_match) / gold_note: 대통령의 실용주의자 표방 발언 확인 가능
- `[A01363]` 자체 물류망을 활용한 택배와 해외 특송 등에 더해 택배 발송부터 수령까지 24시간 안에 초고속 배송하는 새로운 서비스를 시작하는 것이다.
  - 예측: 검증불가(no_match) / gold_note: 24시간 배송 서비스 도입 여부를 공지로 확인 가능
- `[A01608]` 피해를 본 고객을 대상으로 보상 절차도 진행하고 있다.
  - 예측: 검증불가(no_match) / gold_note: 보상 절차 진행 여부를 기업 공지로 확인 가능
- `[A00294]` ‘쌀 치아바타’도 있다.
  - 예측: 검증불가(no_match) / gold_note: 해당 제품의 존재·판매 여부 확인 가능
- `[A00196]` 서울중앙지법은 이날 오후 11시쯤 윤 대통령 측의 체포적부심 청구를 기각했다.
  - 예측: 검증불가(no_match) / gold_note: 체포적부심 기각 시각과 결정을 법원 기록으로 확인 가능
- `[A01587]` 한 전 총리는 권위주의적인 조직들의 행위에 대해 “영어로 이야기하면 ‘rule by law(법을 통한 지배)’인데, 우리가 지향해야 하는 것은 그것이 아니라 ‘rule of law(법의 지배)’”라고 했다.
  - 예측: 검증불가(no_match) / gold_note: 해당 발언의 표현과 맥락을 영상·기록으로 확인 가능
- `[A02436]` 신생아를 포함한 미성년자 몫의 소비쿠폰은 세대주인 부모가 받는다.
  - 예측: 검증불가(no_match) / gold_note: 미성년자 소비쿠폰 수령 규정을 지침으로 확인 가능
- `[A01613]` 상임선대위원장은 권영세 비대위원장, 공동선대위원장엔 권성동 원내대표와 주호영·나경원·안철수 의원과 양향자 전 의원, 황우여 전 대표, 총괄선대본부장은 윤재옥 의원이 맡는다.
  - 예측: 검증불가(no_match) / gold_note: 선대위 인선 명단을 공식 발표로 확인 가능
- `[A01353]` 하지만 군사전문기자 출신 국민의힘 유용원 의원은 “전 세계 AI 기업 중 선두권에 있는 팔란티어가 마치 군사용 AI만 다루는 것으로 사실을 왜곡하고 있다”며 “방산뿐만 아니라 민간 회사들도 팔란티어와 협력을 통해 스마트시티·금융·헬스케어 등 다양한 산업에 AI를 활용하려고 하고 있다”고 했다.
  - 예측: 검증불가(no_match) / gold_note: 팔란티어의 민간·방산 활용 분야를 사업자료로 확인 가능
- `[A01240]` 한편, 2023년 이후 중국 당국의 주요 광물에 대한 수출 통제 조치는 앞서 5차례 이뤄졌다.
  - 예측: 검증불가(no_match) / gold_note: 중국의 수출 통제 조치 횟수를 공식 발표로 확인 가능
- `[A00611]` KB증권은 STO 사업 부서를 디지털 관련 업무 부서 산하로 옮기며 소속 직원들이 다른 업무를 병행하도록 했다.
  - 예측: 검증불가(no_match) / gold_note: 조직 개편과 직원 겸무 여부를 회사 자료로 확인 가능
- `[A00476]` 왜냐하면 보통주 자본비율의 분자(分子)에는 보통주자본이, 분모(分母)에는 위험가중자산을 넣어 계산하는데, 해외 위험자산의 원화 평가액이 늘어나면 분모가 늘어나 비율은 낮아지기 때문이다.
  - 예측: 검증불가(no_match) / gold_note: 보통주자본비율 산식과 환율 영향 구조 확인 가능
- `[A02019]` 김대중 정부는 나를 공정거래위원장으로 유임하면서 ‘경제 관련 규제는 공정위원장이 총대를 메고 다 풀어보라’고 했다.
  - 예측: 검증불가(no_match) / gold_note: 공정위원장 유임과 당시 지시 발언 확인 가능
- `[A02380]` 3일 내란 특별검사팀에 소환된 김주현 전 민정수석이 오후 9시 57분 조사를 마치고 귀가했다.
  - 예측: 검증불가(no_match) / gold_note: 소환 조사 종료 시각과 귀가 사실 확인 가능

## False Positive 사례 (규칙이 과잉 포집한 문장)

- `[A01891]` ◇연 3%대 예금 실종 이렇게 돈이 상호금융권으로 흘러온 주된 이유는 은행과 저축은행의 금리 매력이 크게 떨어졌기 때문이다.
  - 예측근거: unit_quantity / gold: 검증불가 / gold_note: 자금 이동 원인에 대한 해석·인과 주장
- `[A01122]` 전체 자영업자 차주의 13.7%에 달한다.
  - 예측근거: unit_quantity / gold: 보류 / gold_note: 무엇이 13.7%인지 주어와 기준이 문장에 없음
- `[A02525]` Video Player is loading. Current Time 0:02 / Duration 1:37 Loaded : 37.09% 0:02 Stream Type LIVE Remaining Time - 1:35 1x Chapters descriptions off , selected subtitles settings , opens subtitles settings dialog subtitles off , selected Ladin , selected This is a modal window. Beginning of dialog window. Escape will cancel and close the window. Text Color White Black Red Green Blue Yellow Magenta Cyan Transparency Opaque Semi-Transparent Background Color Black White Red Green Blue Yellow Magenta Cyan Transparency Opaque Semi-Transparent Transparent Window Color Black White Red Green Blue Yellow Magenta Cyan Transparency Transparent Semi-Transparent Opaque Font Size 50% 75% 100% 125% 150% 175% 200% 300% 400% Text Edge Style None Raised Depressed Uniform Dropshadow Font Family Proportional Sans-Serif Monospace Sans-Serif Proportional Serif Monospace Serif Casual Script Small Caps End of dialog window.
  - 예측근거: unit_quantity / gold: 검증불가 / gold_note: 영상 플레이어 설정 문구로 사실 주장이 아님
- `[A00600]` 1위인 멕시코가 자국 브랜드 없이 미국 자동차 빅3인 GM, 포드, 스텔란티스 등과 일본 자동차의 생산 기지 역할에 머무는 것을 감안하면 사실상 1위인 셈이다.
  - 예측근거: unit_quantity / gold: 보류 / gold_note: ‘사실상 1위’는 조건을 붙인 해석적 순위
- `[A02447]` 이 발표는 미국이 한일 양국의 최우선순위인 자동차 관세를 포함한 ‘무역확장법 232조’ 품목별 관세의 완화는 수용하지 않을 것임을 시사한다”고 했다.
  - 예측근거: unit_quantity / gold: 검증불가 / gold_note: 관세 협상 결과를 시사한다는 해석
- `[A01251]` 트렁크가... 현대차·벤츠·BMW... 신차 격전지 된 '2025 서울모빌리티쇼' 3일 경기도 고양시 킨텍스에서 열린 국내 최대 모터쇼 ‘2025 서울모빌리티쇼’ 미디어 데이에서 현대차·기아, 메르세데스-벤츠, BMW를 비롯한... 기아, 첫 전기 세단 'EV4' 판매 시작 기아는 신형 전기차 EV4의 판매를 11일부터 시작한다.
  - 예측근거: numeric_plus_trend / gold: 보류 / gold_note: 서로 다른 기사 제목·판매 일정이 혼합된 문장
- `[A01953]` 이 회사들은 매출 기준 세계 상위 10위 안팎의 대형 제약사다.
  - 예측근거: unit_quantity / gold: 보류 / gold_note: ‘이 회사들’의 대상이 문장만으로 식별되지 않음
- `[A01338]` 코스피 코스닥 증권 Video Player is loading. Current Time 0:01 / Duration 1:37 Loaded : 37.09% 0:01 Stream Type LIVE Remaining Time - 1:36 1x Chapters descriptions off , selected subtitles settings , opens subtitles settings dialog subtitles off , selected Ladin , selected This is a modal window. Beginning of dialog window. Escape will cancel and close the window. Text Color White Black Red Green Blue Yellow Magenta Cyan Transparency Opaque Semi-Transparent Background Color Black White Red Green Blue Yellow Magenta Cyan Transparency Opaque Semi-Transparent Transparent Window Color Black White Red Green Blue Yellow Magenta Cyan Transparency Transparent Semi-Transparent Opaque Font Size 50% 75% 100% 125% 150% 175% 200% 300% 400% Text Edge Style None Raised Depressed Uniform Dropshadow Font Family Proportional Sans-Serif Monospace Sans-Serif Proportional Serif Monospace Serif Casual Script Small Caps End of dialog window.
  - 예측근거: unit_quantity / gold: 검증불가 / gold_note: 영상 플레이어 설정 문구로 사실 주장이 아님
- `[A00100]` “한국이 겪는 어려움에는 0.7명이라는 낮은 출산율이 영향을 끼쳤다.
  - 예측근거: unit_quantity / gold: 보류 / gold_note: 출산율 수치와 인과 해석이 섞인 혼합 주장
- `[A02220]` 이 같은 증가율은 상담이 접수되는 품목들 중에 가장 높았고 신용카드(110%), 인터넷교육서비스(107%)보다 증가율이 높았다.
  - 예측근거: unit_quantity / gold: 보류 / gold_note: 비교 대상 품목과 기준 증가율이 앞 문맥에 의존
- `[A00603]` 이인영 의원은 “자영업자의 채무불이행이 급증한 것은 경제에 심각한 경고 신호”라며 “특히 생계형 자영업자가 많은 60대 이상 고령층의 연체율이 급증한 현실은 단순한 경제 문제가 아니라 사회적 위기로 받아들여야 한다”고 했다.
  - 예측근거: numeric_plus_trend / gold: 검증불가 / gold_note: 경제 상황을 경고·사회적 위기로 평가한 발언
- `[A02120]` 박영규는 “나이 먹어서 아프니까 2~3배는 더 아프고 죽겠더라”며 “‘내가 죽으면 어떻게 하지?’, ‘아내와 딸은 어떡하지?’ 하며 처음으로 많은 생각을 하게 됐다.
  - 예측근거: unit_quantity / gold: 검증불가 / gold_note: 개인의 통증과 심경을 표현한 주관적 진술