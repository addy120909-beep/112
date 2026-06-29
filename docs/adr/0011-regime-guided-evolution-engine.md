# ADR-0011: Regime-Guided Evolution Engine V4.0-AC

缂栧彿: ADR-0011

鏃ユ湡: 2026-06-28

鐘舵€? Accepted

## 闂锛圕ontext锛?
Dual Core Arbitrage Evolver V3.1 宸茬粡閫氳繃 ADR-0010 鎷嗗垎鍑?Trade Engine銆丼ampling Engine銆丼hadow Trade Engine 鍜?Dataset Builder銆傚綋鍓嶇郴缁熷彲浠ヨ褰?near-miss銆乥orderline銆乻hadow trend 鍜?trade sample锛屽苟鐢熸垚璁粌鏁版嵁銆?
涓嬩竴闃舵 V4.0-AC 鐨勭洰鏍囦笉鏄彁楂樼湡瀹炰笅鍗曢鐜囷紝鑰屾槸鎶?V3.1 鐨?sampling / shadow / training dataset 鍗囩骇涓衡€滃競鍦虹姸鎬佽瘑鍒?+ 绛栫暐鍩哄洜杩涘寲瀹為獙瀹も€濄€?
鏈闇€姹傛秹鍙婏細

- 鏂板 Regime Intelligence Layer銆?- 鏂板 Strategy Genome 閰嶇疆浣撶郴銆?- 鏂板 Evolution Engine銆丮utation Engine銆丗itness Evaluator銆丼urvival Selector銆丳romotion Gate銆?- 鎵╁睍 training dataset schema銆?- 鎵╁睍 Trade Engine 瀹夊叏闅旂銆?- 鏂板澶氫釜杩愯鑴氭湰鍜屾姤鍛娿€?
杩欏睘浜庨噸澶ф灦鏋勮皟鏁淬€佸涔犻€昏緫璋冩暣銆侀闄╄竟鐣岃皟鏁村拰闀挎湡鏁版嵁缁撴瀯璋冩暣銆傛牴鎹?Constitution 涓?ADR 瑙勫垯锛屽繀椤诲厛鎻愬嚭 ADR锛岀瓑寰呬汉宸ョ‘璁ゅ悗鍐嶅紑鍙戙€?
## 鍙€夋柟妗堬紙Options锛?
### 鏂规 A锛氱洿鎺ュ湪 V3.1 绛栫暐鑴氭湰鍐呭姞鍏?regime 鍜?evolution 閫昏緫

浼樼偣:
- 鏀瑰姩鍏ュ彛灏戙€?- 鑳藉揩閫熻皟鐢ㄧ幇鏈夊瓧娈靛拰 runtime state銆?
缂虹偣:
- 绛栫暐鑴氭湰浼氱户缁啫鑳€銆?- 瀹规槗娣锋穯鎵ц淇″彿銆侀噰鏍蜂俊鍙峰拰杩涘寲瀹為獙淇″彿銆?- Mutation / Promotion 鍙兘璇Е鐪熷疄鎵ц璺緞銆?- 涓嶅埄浜庨暱鏈熺淮鎶ゅ拰瀹¤銆?
### 鏂规 B锛氫粎鍋氱绾垮垎鏋愯剼鏈紝涓嶅缓绔嬮暱鏈熸ā鍧?
浼樼偣:
- 瀹夊叏锛屽畬鍏ㄤ笉纰版墽琛岃矾寰勩€?- 瀹炵幇鎴愭湰杈冧綆銆?
缂虹偣:
- 鏃犳硶褰㈡垚鍙鐢ㄧ殑 Regime Intelligence 鍜?Evolution Engine銆?- Strategy Genome 缂哄皯缁熶竴 schema銆?- Promotion / Survival / Fitness 閫昏緫瀹规槗鏁ｈ惤鍦ㄨ剼鏈噷銆?- 涓嶅埄浜?Mission Control 鍚庣画灞曠ず AI 瀛︿範鎴愭灉銆?
### 鏂规 C锛氬缓绔嬬嫭绔?V4.0-AC 鍥涘眰瀹為獙鏋舵瀯

寤虹珛鐙珛妯″潡锛?
- `src/regime/`: 甯傚満鐘舵€佽瘑鍒紝鍙褰撳墠涓庡巻鍙茬壒寰侊紝涓嶈 future label銆?- `strategy_genomes/`: 绛栫暐鍩哄洜閰嶇疆锛屼笉鏄墽琛屼唬鐮併€?- `src/evolution/`: mutation銆乫itness銆乻election銆乸romotion gate銆?- `scripts/`: regime classifier銆乪volution cycle銆乤nalysis scripts銆?
浼樼偣:
- 娓呮櫚闅旂鎵ц銆侀噰鏍枫€佸涔犲拰杩涘寲銆?- Regime 涓嶄娇鐢?future_return锛岄伩鍏嶆暟鎹硠婕忋€?- Genome 榛樿 shadow/backtest锛屼笉鐩存帴鎵ц銆?- Promotion 鍙骇鐢?candidate锛屼笉浠ｈ〃鍏佽涓嬪崟銆?- 绗﹀悎 Constitution 鐨勫彲瑙ｉ噴銆佸彲瀹¤銆侀暱鏈熻繘鍖栫洰鏍囥€?
缂虹偣:
- 鏀瑰姩鑼冨洿杈冨ぇ銆?- 闇€瑕佹柊澧炶緝澶氭祴璇曞拰鏂囨。銆?- 闇€瑕佺淮鎶ゆ柊鐨?schema銆佹姤鍛婂拰閰嶇疆鏂囦欢銆?
## 鏈€缁堝喅瀹氾紙Decision锛?
閫夋嫨鏂规 C锛氬缓绔嬬嫭绔嬬殑 Regime-Guided Evolution Engine V4.0-AC銆?
V4.0-AC 鐨勭増鏈悕绉颁负锛?
Regime-Guided Evolution Engine锛堟満鍒跺紩瀵兼紨鍖栧紩鎿庯級

鏍稿績瀹氫綅锛?
- 瀹冩槸鐮旂┒ / 瀛︿範 / 杩涘寲瀹為獙绯荤粺銆?- 瀹冧笉鏄氦鏄撴墽琛岀郴缁熴€?- 瀹冧笉鑳界洿鎺ヤ笅鍗曘€?- 瀹冧笉鑳界粫杩?Trade Engine銆?- 瀹冧笉鑳戒慨鏀圭湡瀹?Trade Engine 瀹夊叏鍙傛暟銆?- 瀹冧笉鑳戒娇鐢?future_return 璁＄畻 regime銆?- 瀹冨彧鑳芥妸閫氳繃璇勪及鐨?genome 鏍囪涓?candidate_strategy锛屽悗缁粛闇€ Trade Engine 涓ユ牸瀹℃牳銆?
### 妯″潡杈圭晫

#### Regime Intelligence Layer

璺緞:
- `src/regime/regime_features.py`
- `src/regime/regime_classifier.py`
- `src/regime/regime_reporter.py`

鑱岃矗:
- 鍙娇鐢ㄥ綋鍓嶅拰鍘嗗彶鐗瑰緛璇嗗埆甯傚満鐘舵€併€?- 杈撳嚭 `regime_type`銆乣regime_confidence`銆乣regime_stability`銆乣regime_transition_risk`銆?- 杈撳嚭 volatility / trend / liquidity / stationarity / correlation 瀛愮姸鎬併€?- 杈撳嚭 `allowed_strategy_families`銆?- 鍐欏叆 `绛栫暐浜ゆ槗鏃ュ織/regime_samples.jsonl`銆?- 鎶?regime 瀛楁琛ュ叆 `training_dataset.csv`銆?
绂佹:
- 绂佹璇诲彇 `future_return_*`銆?- 绂佹璇诲彇 `future_spread_return_*`銆?- 绂佹璇诲彇 MFE / MAE銆?- 绂佹瑙﹀彂涓嬪崟銆?
#### Strategy Genome

璺緞:
- `strategy_genomes/base_stat_arb.json`
- `strategy_genomes/base_trend_shadow.json`
- `strategy_genomes/base_hybrid_mean_reversion.json`
- `strategy_genomes/base_hybrid_trend.json`
- `strategy_genomes/mutated/`

鑱岃矗:
- 瀹氫箟绛栫暐瑙勫垯閰嶇疆銆?- 淇濆瓨 entry / exit / filters / risk_limits / regime_bias / mutation_bounds / promotion_status銆?- 浣滀负 shadow/backtest/evolution 鐨勭爺绌跺璞°€?
绂佹:
- 绂佹鍖呭惈 live/simulated trading 鍒囨崲瀛楁銆?- 绂佹鍖呭惈 API key銆乪xchange mode銆乷rder execution path銆?- 绂佹鍏抽棴 Trade Engine 椋庢帶銆?- 绂佹鍐?`execution_allowed=true`銆?
#### Evolution Engine

璺緞:
- `src/evolution/genome_loader.py`
- `src/evolution/mutation_engine.py`
- `src/evolution/fitness_evaluator.py`
- `src/evolution/survival_selector.py`
- `src/evolution/promotion_gate.py`

鑱岃矗:
- 鍔犺浇 base genome銆?- 鍦ㄧ櫧鍚嶅崟瀛楁鍐呯敓鎴?mutation銆?- 浣跨敤宸插～鍏?label 鐨勮缁冩牱鏈绠?fitness銆?- 鎸?survival rules 鏇存柊閫夋嫨鎶ュ憡銆?- 鎸?promotion gate 瑙勫垯鎶婂悎鏍?genome 鏍囪涓?candidate銆?
绂佹:
- 绂佹淇敼鐪熷疄 Trade Engine 瀹夊叏鍙傛暟銆?- 绂佹淇敼 API 閰嶇疆銆佹墽琛屽嚱鏁般€乻ource銆乪xecution_allowed銆?- 绂佹鎶?candidate 瑙嗕负鍙笅鍗曡鍙€?
#### Promotion Gate

鑱岃矗:
- 鍙妸鍚堟牸 genome 鏍囪涓?`candidate`銆?- 杈撳嚭 promotion report銆?- 鍐欏畨鍏ㄦ棩蹇椼€?
鏈€浣庢潯浠?
- `min_labeled_samples >= 500`
- `min_regime_coverage_days >= 7`
- `avg_future_spread_return_4h_after_cost > 0`
- `win_rate_4h >= 0.52`
- `max_drawdown_proxy <= configured_limit`
- `overfit_penalty <= configured_limit`
- `regime_coverage >= 2`
- `no_data_leakage_detected = true`

绂佹:
- 绂佹鍐?`execution_allowed=true`銆?- 绂佹淇敼 Trade Engine 鍙傛暟銆?- 绂佹缁曡繃鐜版湁椋庢帶銆?
### Trade Engine 闅旂

Trade Engine 蹇呴』鎷掔粷浠ヤ笅 source:

- `shadow_trade`
- `sampling_only`
- `evolution_backtest`
- `mutated_genome`

濡傛灉浣跨敤 `candidate_strategy`:

- genome `promotion_status` 蹇呴』鏄?`candidate`銆?- 浠嶅繀椤婚€氳繃鎵€鏈夌幇鏈夐鎺э細zscore銆乧ost coverage銆丄DF銆丒ngle-Granger score銆丠urst銆乭alf-life銆乥eta jump銆乷rderbook cost銆丄PI cooldown銆乴oss soft stop銆?
杩濊鏃?

- 鎷掔粷涓嬪崟銆?- 涓嶅穿婧冦€?- 鍐欏叆 safety log銆?- `execution_rejected_by_safety_assertion=true`
- `safety_assertion_reason=<reason>`

## 褰卞搷锛圕onsequences锛?
浼樼偣:
- 寤虹珛鍙В閲婄殑甯傚満鐘舵€佽瘑鍒眰銆?- 寤虹珛鍙璁＄殑绛栫暐鍩哄洜瀹為獙浣撶郴銆?- 璁?Optimizer / Evolution 鍙兘鎻愬嚭鍊欓€夛紝涓嶇洿鎺ユ敼鎵ц灞傘€?- 鍑忓皯 future label 鏁版嵁娉勬紡椋庨櫓銆?- 涓?Mission Control 鍚庣画灞曠ず AI 瀛︿範鎴愭灉鎻愪緵缁撴瀯鍖栨潵婧愩€?
椋庨櫓:
- 鏂版ā鍧楄緝澶氾紝娴嬭瘯鍜岀淮鎶ゆ垚鏈彁楂樸€?- 濡傛灉 regime classifier 璇敤 future label锛屼細姹℃煋鍚庣画 fitness銆?- 濡傛灉 mutation 鐧藉悕鍗曚笉涓ユ牸锛屽彲鑳借鏀瑰畨鍏ㄥ弬鏁般€?- 濡傛灉 Promotion Gate 璇箟涓嶆竻锛岀敤鎴峰彲鑳借瑙?candidate 绛変簬鍙氦鏄撱€?
鏈潵闄愬埗:
- V4.0-AC 榛樿 shadow/backtest/evolution-only銆?- 浠讳綍 genome 鏅嬬骇 candidate 鍚庝粛涓嶅厑璁哥洿鎺ヤ笅鍗曘€?- 浠讳綍鏀瑰彉 Trade Engine 瀹夊叏闃堝€笺€佺湡瀹炴墽琛岃矾寰勬垨瀹炵洏淇濇姢鍘熷垯鐨勯渶姹傦紝蹇呴』鏂板 ADR銆?- 浠讳綍鎶?evolution 缁撴灉鑷姩閮ㄧ讲鍒板疄鐩樻垨妯℃嫙鐩樻墽琛屽眰鐨勯渶姹傦紝蹇呴』鏂板 ADR 骞剁瓑寰呬汉宸ョ‘璁ゃ€?
## 鏈潵鏄惁鍏佽淇敼锛?
鍏佽缁嗗寲锛屼絾涓嶅厑璁稿彇娑堜互涓嬬孩绾匡細

- Evolution Engine 涓嶇洿鎺ヤ笅鍗曘€?- Mutation Engine 涓嶄慨鏀?Trade Engine 瀹夊叏鍙傛暟銆?- Regime Intelligence 涓嶄娇鐢?future_return / MFE / MAE銆?- Promotion Gate 鍙骇鐢?candidate锛屼笉浜х敓鎵ц璁稿彲銆?- Candidate 浠嶅繀椤婚€氳繃 Trade Engine 鍜?Risk Engine銆?
鍏佽淇敼鏉′欢:
- 鏂版柟妗堟洿鍙В閲娿€佹洿鍙璁°€佹洿瀹夊叏銆?- 鏇存柊 Architecture銆丳roject Memory銆並nowledge Base 鍜屾祴璇曘€?- 濡傛灉娑夊強鎵ц鏉冮檺銆佹暟鎹?schema銆佸涔犻€昏緫鎴栭闄╄竟鐣岋紝蹇呴』鏂板 ADR銆?
