# -*- coding: utf-8 -*-
"""Marble 高中扩展层（History / Geography · Grade 9-12）的编写账本。

一次生成四份文件：
  data/marble_hs/topics_hs_history.json        + dependencies_hs_history.json
  data/marble_hs/topics_hs_geography.json      + dependencies_hs_geography.json

口径（见 docs/marble-hs-history.md、docs/marble-hs-geography.md）：
  1. 字段与 os-taxonomy v1 的 topics.json 同构；subject 分别为 History / Geography。
  2. id 前缀：历史 mtx_hist_、地理 mtx_geo_，与 base 的 mt_ 和数学/英语层都不冲突。
  3. domain 只复用上游既有域。历史：Historical Thinking / Ancient Egypt /
     Ancient Greece & Rome / Medieval Times / Modern History / Family & Community History；
     地理：Maps & Spatial Skills / Places & Environments（Marble 地理只有这两个域，共 34 条）。
  4. 锚点只用 **C3 Framework 的 9-12 档**（c3-social-studies）。注意 C3 在 Marble 缓存里
     `textIncluded=false`，条目只有编号、没有正文，所以学段按 code 后缀判（D-346）；
     每条码对应的技能短名由本项目自写，逐条列在 docs 里，不复制 C3 原文。
  5. 年龄轴 G9=14-15 … G12=17-18；hard 边前置起龄不得超过本主题起龄。
  6. 每个根话题挂一条回 base 的边（base 历史最深 14 岁、地理最深 12 岁）。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "marble_hs")
BASE_SHA = "f81676d305ecdaaff44e958747dc454c225debd431ecfd6a56c88ba0e12cf63e"
BASE_COUNT = 1810
BASE_EDGES = 3796

HT = "Historical Thinking"
AE = "Ancient Egypt"
GR = "Ancient Greece & Rome"
MT = "Medieval Times"
MH = "Modern History"
FH = "Family & Community History"
MS = "Maps & Spatial Skills"
PE = "Places & Environments"

# ================================================================ History
# (id, type, domain, name, age_start, age_end, codes, description, evidence, prompt)
HIST_TOPICS = [
    # ---------------- 历史思维 · 提问与取源 ----------------
    ("qs_compelling", "CONCEPTUAL", HT, "Compelling and Supporting Questions", 14, 15,
     ["D1.1.9-12"],
     "Turn a topic into a compelling question about an enduring issue, then break it into supporting questions that can actually be answered from available sources.",
     ["Rewrite 'the Industrial Revolution' as a question about who gained and who lost",
      "Split one compelling question into three answerable supporting questions"],
     "Can {{name}} turn a topic into a question worth arguing, and into smaller questions the sources can answer?"),

    ("qs_experts", "META", HT, "Disagreement Among Historians", 16, 17,
     ["D1.2.9-12"],
     "Explain where historians and social scientists agree and disagree about a concept or interpretation, and locate the disagreement in evidence, method or framing rather than in carelessness.",
     ["Name the point two historians dispute and why their evidence differs",
      "Distinguish a disagreement about facts from one about how to frame them"],
     "Can {{name}} say exactly what two historians disagree about and what kind of disagreement it is?"),

    ("qs_contexts", "CONCEPTUAL", HT, "Contexts That Shape an Inquiry", 15, 16,
     ["D1.3.9-12"],
     "Explain how economic, political, social, geographic and cultural contexts shape which questions a society asks about its past, and which it avoids.",
     ["Show why a question about empire became urgent in one decade and not another",
      "Name the context that made a topic unaskable at the time"],
     "Can {{name}} explain why a question becomes askable when it does, rather than treating it as timeless?"),

    ("qs_sources_choose", "PROCEDURAL", HT, "Choosing Sources for a Question", 14, 15,
     ["D1.4.9-12"],
     "Decide which kinds of sources could answer a given question, and justify why some promising-looking sources cannot settle it.",
     ["List three source types that could answer a wage question and one that cannot",
      "Say what a diary could and could not establish about prices"],
     "Can {{name}} pick sources that could actually answer the question, and say why others cannot?"),

    ("qs_gather", "PROCEDURAL", HT, "Gathering Information from Multiple Sources", 15, 16,
     ["D1.5.9-12"],
     "Gather relevant information from multiple sources, keeping track of who produced each one, when, and for whom, so the notes can be audited later.",
     ["Keep a source log with maker, date and purpose for each note",
      "Mark which notes are direct quotation and which are inference"],
     "Does {{name}}'s research record show where each note came from and how far it can be trusted?"),

    # ---------------- 历史思维 · 史料判读 ----------------
    ("src_sourcing", "PROCEDURAL", HT, "Sourcing: Maker, Date, Audience, Purpose", 14, 15,
     ["D2.His.11.9-12"],
     "Judge how useful a source is for a specific inquiry by its maker, date, place of origin, intended audience and purpose, and say what that judgement rules out.",
     ["Show how a propaganda poster's audience limits what it can prove",
      "Explain why a later memoir is useful for memory but weak for dates"],
     "Can {{name}} judge a source by who made it, when and for whom, and say what it therefore cannot prove?"),

    ("src_corroborate", "PROCEDURAL", HT, "Corroborating Sources and Their Interpretations", 15, 16,
     ["D2.His.9.9-12"],
     "Analyse the relationship between a set of sources and the secondary interpretations built from them, showing where an interpretation leans on one source and where sources pull apart.",
     ["Identify the single source a textbook claim rests on",
      "Show two sources that conflict and how a historian resolved them"],
     "Can {{name}} show which sources an interpretation leans on, and where those sources disagree?"),

    ("src_limits", "META", HT, "Limits of Evidence", 15, 16,
     ["D2.His.10.9-12"],
     "Detect possible limitations in different kinds of evidence and in competing secondary interpretations, including silence, survival bias and the interests of the record keeper.",
     ["Name who is absent from a tax roll and why that absence matters",
      "Explain why surviving letters over-represent the literate"],
     "Can {{name}} name what a body of evidence systematically cannot show, not only what it does show?"),

    # ---------------- 历史思维 · 语境与视角 ----------------
    ("ctx_time_place", "CONCEPTUAL", HT, "Events in Their Own Time and Place", 14, 15,
     ["D2.His.1.9-12"],
     "Explain how an event was shaped by the particular circumstances of its time and place as well as by broader historical contexts, and resist judging it only by present standards.",
     ["Show which of a decision's features only make sense in its own century",
      "Name the wider context that made a local conflict possible"],
     "Can {{name}} explain an event through its own circumstances without either excusing it or judging it anachronistically?"),

    ("persp_people", "CONCEPTUAL", HT, "Perspectives Within an Era", 15, 16,
     ["D2.His.4.9-12", "D2.His.5.9-12"],
     "Analyse the interacting factors that shaped how people in a past era saw their world, and explain how those contexts still shape the categories people use to describe it.",
     ["Show how a merchant and a peasant could read the same harvest differently",
      "Name the assumption a modern reader imports into a past debate"],
     "Can {{name}} reconstruct how people in the past saw their situation, including views they would not share?"),

    ("persp_historian", "META", HT, "How the Historian's Position Shapes the History", 16, 17,
     ["D2.His.6.9-12"],
     "Analyse how the perspectives of those writing history shaped the history they produced, including what their questions made visible and what their position made invisible.",
     ["Show how a national history's audience shaped what it left out",
      "Compare two accounts written from opposite sides of a conflict"],
     "Can {{name}} explain how a historian's own position shaped the account, not only what the account says?"),

    ("persp_present", "META", HT, "How the Present Shapes Readings of the Past", 16, 17,
     ["D2.His.7.9-12", "D2.His.8.9-12"],
     "Explain how present-day perspectives and current events shape interpretations of the past, and analyse how a contemporary controversy can reopen a historical question.",
     ["Show how a recent movement changed which history gets taught",
      "Trace a present-day debate back to the past it re-reads"],
     "Can {{name}} show how today's concerns change the questions asked of the past, and say so explicitly?"),

    # ---------------- 历史思维 · 变化、因果、解释 ----------------
    ("change_continuity", "CONCEPTUAL", HT, "Change and Continuity", 14, 15,
     ["D2.His.2.9-12"],
     "Analyse change and continuity across an era, naming what changed for whom, what stayed the same, and how the pace of change differed between groups.",
     ["Show what stayed the same for rural workers while industry changed",
      "Name a continuity that survives a political revolution"],
     "Can {{name}} say what changed, for whom, and what did not change at all?"),

    ("significance", "CONCEPTUAL", HT, "Historical Significance Over Time", 15, 16,
     ["D2.His.3.9-12"],
     "Assess how the significance of an individual's or group's actions changed over time and was shaped by context, rather than fixing significance once and for all.",
     ["Show how a reformer's reputation rose and fell across a century",
      "Explain why an unnoticed act mattered more later than at the time"],
     "Can {{name}} explain why something mattered more or less at different points in time?"),

    ("cause_multi", "CONCEPTUAL", HT, "Multiple and Interacting Causes", 15, 16,
     ["D2.His.14.9-12"],
     "Analyse multiple and interacting causes and effects of a past event, distinguishing necessary from sufficient conditions and showing which causes reinforced each other.",
     ["Separate the conditions that made a revolt possible from the spark",
      "Show two causes that only work together"],
     "Can {{name}} weigh several causes against each other instead of naming one and stopping?"),

    ("cause_trigger", "CONCEPTUAL", HT, "Long-Term Causes and Triggers", 16, 17,
     ["D2.His.15.9-12"],
     "Distinguish long-term causes from triggering events and build a historical argument that assigns each its proper weight.",
     ["Show why the assassination alone could not have caused a war",
      "Rank three long-term pressures by how much they explain"],
     "Can {{name}} keep long-term pressures and the immediate trigger apart when arguing about causes?"),

    ("interp_compare", "META", HT, "Critiquing Rival Interpretations", 16, 17,
     ["D2.His.17.9-12"],
     "Critique the central arguments of secondary works on a related topic, judging credibility, validity and evidentiary support rather than preferring the account that reads better.",
     ["Compare two books' theses and test each against the same sources",
      "Name the evidence an interpretation would need and does not have"],
     "Can {{name}} judge rival interpretations by their evidence rather than by how convincing they sound?"),

    ("interp_sources_used", "META", HT, "The Sources Behind a Secondary Account", 16, 17,
     ["D2.His.13.9-12"],
     "Critique the appropriateness of the sources a secondary interpretation relies on, including whether those sources could bear the weight the argument puts on them.",
     ["Check whether a claim about ordinary life rests only on elite writings",
      "Show where a secondary work's evidence is thinner than its conclusion"],
     "Can {{name}} tell whether the sources behind an account could actually support its claims?"),

    ("arg_evidence", "PROCEDURAL", HT, "Integrating Evidence into an Argument", 17, 18,
     ["D2.His.16.9-12"],
     "Integrate evidence from multiple relevant sources and interpretations into a reasoned argument about the past, with claims, evidence and counter-evidence in view.",
     ["Build an argument that uses a hostile source against its own side",
      "Answer the strongest counter-evidence before concluding"],
     "Does {{name}}'s historical argument use several sources, including ones that cut against the claim?"),

    ("inquiry_extend", "PROCEDURAL", HT, "Following New Questions into New Sources", 17, 18,
     ["D2.His.12.9-12"],
     "Use questions raised by one set of sources to pursue further inquiry, and identify what new evidence would be needed to answer them.",
     ["Turn a gap in the record into the next research question",
      "Name the archive that could settle the question and why it might not exist"],
     "When {{name}} hits a gap, do they turn it into a next question and a next source, rather than stopping?"),

    # ---------------- 内容 · 古代 ----------------
    ("anc_nile", "CONCEPTUAL", AE, "River, Surplus and the Egyptian State", 14, 15,
     ["D2.His.1.9-12"],
     "Explain how the Nile's flood cycle, agricultural surplus and labour organisation made a centralised state possible, and how that state's needs reshaped the river's use.",
     ["Connect the flood calendar to the tax year",
      "Show what the state needed from farmers and what it gave back"],
     "Can {{name}} connect an environmental cycle to the kind of state that grew around it?"),

    ("anc_polis", "CONCEPTUAL", GR, "The Greek Polis and Who Counted as Citizen", 14, 15,
     ["D2.His.4.9-12"],
     "Analyse how the Greek polis defined citizenship, who was excluded from it, and how those exclusions shaped the political ideas the polis produced.",
     ["Name three groups inside Athens who could not vote",
      "Show how exclusion made a particular idea of freedom possible"],
     "Can {{name}} explain who was left out of citizenship and how that shaped the politics that followed?"),

    ("anc_rome", "CONCEPTUAL", GR, "From Republic to Empire", 14, 15,
     ["D2.His.2.9-12"],
     "Analyse what changed and what persisted as Rome moved from republic to empire, including which republican institutions survived in form but not in power.",
     ["Show which offices continued while real power moved elsewhere",
      "Name a republican practice that outlived the republic"],
     "Can {{name}} separate what really changed from what kept its old name under the empire?"),

    ("anc_belief", "CONCEPTUAL", AE, "Belief Systems and Political Power in Antiquity", 14, 15,
     ["D2.His.5.9-12"],
     "Explain how belief systems legitimated political authority in ancient societies, and how those beliefs were also used to contest it.",
     ["Show how a ruler's legitimacy was argued in religious terms",
      "Name a case where the same belief was turned against the ruler"],
     "Can {{name}} show how belief supported power and also gave people a language to resist it?"),

    # ---------------- 内容 · 中世纪 ----------------
    ("med_feudal", "CONCEPTUAL", MT, "Feudal Bonds and the Manorial Economy", 15, 16,
     ["D2.His.1.9-12"],
     "Explain how obligations between lords, vassals and peasants organised land, labour and protection, and how local conditions produced very different versions of the same arrangement.",
     ["Show what each party owed and received in the arrangement",
      "Explain why the same system looked different in two regions"],
     "Can {{name}} explain feudalism as a set of obligations that varied by place, not a single uniform system?"),

    ("med_islam", "CONCEPTUAL", MT, "The Islamic Golden Age and the Transfer of Knowledge", 15, 16,
     ["D2.His.1.9-12"],
     "Explain how trade routes, patronage and translation moved mathematics, medicine and philosophy between civilisations, and how those conditions made a period of intense scholarship possible.",
     ["Trace one text's route from Greek to Arabic to Latin",
      "Show what patronage made possible that war did not"],
     "Can {{name}} explain how ideas travelled and who paid for them to be preserved?"),

    ("med_crusade", "CONCEPTUAL", MT, "The Crusades as Exchange as well as War", 15, 16,
     ["D2.His.14.9-12"],
     "Analyse the Crusades as both warfare and exchange, tracing the trade, technology and ideas that moved along with armies and assessing which consequences lasted longest.",
     ["Name three things that moved with the armies besides soldiers",
      "Weigh a short-term military outcome against a long-term cultural one"],
     "Can {{name}} explain what the Crusades changed beyond the battlefield, and which effects lasted?"),

    ("med_plague", "CONCEPTUAL", MT, "Plague, Labour and the End of Serfdom", 15, 16,
     ["D2.His.14.9-12"],
     "Analyse how the Black Death interacted with existing labour arrangements, rising wages and landlord responses, and why the same shock produced different outcomes in different regions.",
     ["Show why labour scarcity strengthened peasants in one region and not another",
      "Trace a wage demand through to a legal response"],
     "Can {{name}} explain a demographic shock through the social relations it hit, not as a single cause?"),

    ("med_trade", "CONCEPTUAL", MT, "Towns, Trade and the Commercial Revival", 15, 16,
     ["D2.His.2.9-12"],
     "Analyse how revived trade and town charters changed everyday life while rural obligations persisted, naming what changed for merchants, artisans and peasants differently.",
     ["Show what a town charter changed for a merchant and what it did not change for a serf",
      "Name a continuity that survived the commercial revival"],
     "Can {{name}} show who gained from commercial revival and who saw almost no change?"),

    # ---------------- 内容 · 近世 ----------------
    ("em_renaissance", "CONCEPTUAL", MH, "Print, Patronage and the Renaissance", 16, 17,
     ["D2.His.1.9-12"],
     "Explain how printing, patronage and urban wealth shaped which classical ideas were recovered, circulated and paid for, and whose work never reached print.",
     ["Show what printing changed about the speed of an argument's spread",
      "Name who could afford to be a patron and what that bought"],
     "Can {{name}} connect a cultural movement to the technology and money that carried it?"),

    ("em_reform", "CONCEPTUAL", MH, "Reformation and Confessional Conflict", 16, 17,
     ["D2.His.14.9-12"],
     "Analyse the Reformation as the interaction of theological dispute, printing, political interest and local grievance, and explain why the same ideas produced different outcomes in different states.",
     ["Show why a ruler's interest decided whether reform took hold",
      "Trace how a printed pamphlet reached people who could not read Latin"],
     "Can {{name}} explain why reform succeeded in one place and was crushed in another?"),

    ("em_columbian", "CONCEPTUAL", MH, "The Columbian Exchange", 16, 17,
     ["D2.His.1.9-12"],
     "Explain how the transfer of crops, animals, people and diseases across the Atlantic reshaped societies on both sides, and how the consequences differed by region and by social position.",
     ["Trace one crop from its arrival to its effect on diet and population",
      "Explain why disease spread faster than any policy"],
     "Can {{name}} explain the exchange as different consequences for different people, not a single 'exchange'?"),

    ("em_slave_trade", "CONCEPTUAL", MH, "The Atlantic Slave Trade and Its Economies", 16, 17,
     ["D2.His.4.9-12"],
     "Analyse the economic and political interests that sustained the Atlantic slave trade, how enslaved people resisted it, and how its profits reached ordinary consumers in Europe.",
     ["Trace a profit from a plantation to a European shop",
      "Name a form of resistance visible in the records"],
     "Can {{name}} explain who profited, how the trade was defended, and how enslaved people resisted?"),

    ("em_science", "CONCEPTUAL", MH, "The Scientific Revolution as a Social Change", 16, 17,
     ["D2.His.2.9-12"],
     "Analyse what changed and what persisted as new methods of inquiry spread, including which institutions adopted them quickly and which authorities resisted.",
     ["Show which institution accepted a new method first and why",
      "Name a continuity in how knowledge was still authorised"],
     "Can {{name}} treat the Scientific Revolution as a change in institutions and authority, not only in ideas?"),

    # ---------------- 内容 · 现代 ----------------
    ("mod_enlighten", "CONCEPTUAL", MH, "Enlightenment Ideas and Revolution", 17, 18,
     ["D2.His.15.9-12"],
     "Distinguish the long-term intellectual and social pressures behind a revolution from the immediate trigger, and assess how much of the outcome the ideas actually explain.",
     ["Separate a fiscal crisis from the ideas that shaped the response",
      "Show which revolutionary measure followed an idea and which followed necessity"],
     "Can {{name}} keep long-term pressures, ideas and the immediate trigger in proportion?"),

    ("mod_industry", "CONCEPTUAL", MH, "Industrialisation and Everyday Life", 16, 17,
     ["D2.His.2.9-12"],
     "Analyse how industrialisation changed work, family life, cities and childhood at different rates for different classes, and what persisted in regions it barely touched.",
     ["Trace one family's working day before and after the factory",
      "Name a region or group the change reached late"],
     "Can {{name}} describe industrialisation as uneven change rather than a single national event?"),

    ("mod_imperial", "CONCEPTUAL", MH, "Imperialism and the Scramble for Africa", 16, 17,
     ["D2.His.14.9-12"],
     "Analyse the interacting economic, political and ideological causes of late-nineteenth-century imperial expansion, and how African polities shaped and resisted it.",
     ["Weigh an economic motive against a strategic one in one case",
      "Show where African resistance changed the outcome"],
     "Can {{name}} explain imperial expansion through several causes and through the resistance it met?"),

    ("mod_ww1", "CONCEPTUAL", MH, "The Origins of the First World War", 16, 17,
     ["D2.His.15.9-12"],
     "Distinguish the alliance structures, imperial rivalry and mobilisation plans that made a general war possible from the July crisis that set it off, and argue about their relative weight.",
     ["Show how a mobilisation timetable removed a decision",
      "Explain why the same crisis a decade earlier did not produce a war"],
     "Can {{name}} argue about causes without collapsing the trigger into the underlying pressures?"),

    ("mod_dictators", "CONCEPTUAL", MH, "Interwar Dictatorships and Mass Politics", 16, 17,
     ["D2.His.14.9-12"],
     "Analyse how economic crisis, weakened institutions, propaganda and mass mobilisation interacted to produce dictatorial rule, and why similar conditions produced different outcomes elsewhere.",
     ["Show which institution's failure mattered most in one case",
      "Explain why a comparable crisis did not end in dictatorship elsewhere"],
     "Can {{name}} explain a dictatorship as several causes interacting, and test it against a case where it did not happen?"),

    ("mod_holocaust", "CONCEPTUAL", MH, "The Second World War and the Holocaust", 17, 18,
     ["D2.His.16.9-12"],
     "Integrate documentary, testimonial and statistical evidence into a reasoned account of how the Holocaust was organised and experienced, using sources that cut against simplification.",
     ["Use a transport list and a survivor's testimony for different questions",
      "Show what a statistic can establish that testimony cannot, and the reverse"],
     "Can {{name}} build an account of the Holocaust from different kinds of evidence without flattening them?"),

    ("mod_coldwar", "CONCEPTUAL", MH, "The Cold War as a Global System", 16, 17,
     ["D2.His.15.9-12"],
     "Analyse the Cold War as a structure of alliances, nuclear deterrence and proxy conflict, separating its long-term logic from the crises that nearly broke it.",
     ["Show how deterrence made some crises manageable and others dangerous",
      "Explain a proxy war through the interests of both patrons"],
     "Can {{name}} explain Cold War crises through the system that produced them?"),

    ("mod_decolon", "CONCEPTUAL", MH, "Decolonisation and New States", 17, 18,
     ["D2.His.2.9-12"],
     "Analyse what changed and what persisted through decolonisation, including how colonial economies, borders and institutions survived independence.",
     ["Show which colonial structure independence left intact",
      "Name a continuity that shaped a new state's first crisis"],
     "Can {{name}} show what independence changed and what the new states inherited unchanged?"),

    ("mod_global", "CONCEPTUAL", MH, "Globalisation since 1990", 17, 18,
     ["D2.His.16.9-12"],
     "Integrate economic, technological and political evidence into an argument about globalisation's effects, differentiating between regions, sectors and groups.",
     ["Show why the same trade opening helped one region and hurt another",
      "Use two data series that point in different directions"],
     "Can {{name}} argue about globalisation with evidence that distinguishes who gained and who lost?"),

    # ---------------- 内容 · 家庭与社区 ----------------
    ("fam_local", "PROCEDURAL", FH, "Local History from Parish and Newspaper Sources", 14, 15,
     ["D2.His.9.9-12"],
     "Reconstruct a local change from parish registers, newspapers and maps, and show where those sources agree, where they diverge and which read the other.",
     ["Compare a newspaper report with a register entry for the same event",
      "Show which source would have known about a death first"],
     "Can {{name}} build a local story from several records and show how they correct each other?"),

    ("fam_migration", "PROCEDURAL", FH, "Family Migration Trails in Public Records", 14, 15,
     ["D2.His.11.9-12"],
     "Use census, ship and employment records to trace a family's movement, and judge each record by who collected it, why, and which people it was likely to miss.",
     ["Explain why a census may undercount a household",
      "Use two records to date a move more precisely than either alone"],
     "Can {{name}} trace a family's movement and say where the records themselves are unreliable?"),
]

# (topic, prerequisite, strength, reason)
HIST_EDGES = [
    # --- 接缝：挂回 base（历史最深 14 岁 / 地理在此借一条 11-12 岁的互联主题） ---
    ("qs_compelling", "mt_TTzJTF-OkG", "soft", "Questioning sources at 8-10 is where question-asking starts"),
    ("src_sourcing", "mt_TTzJTF-OkG", "hard", "Sourcing extends the earlier habit of interrogating a source"),
    ("src_corroborate", "mt_wWlZoLQBR6", "hard", "Checking sources against each other is the base form of corroboration"),
    ("src_limits", "mt_Lu4H4mbsqO", "hard", "Evidence versus interpretation is where limits first appear"),
    ("persp_people", "mt_IlyE-Sm8k5", "hard", "Understanding people in their own time is the base form of perspective work"),
    ("change_continuity", "mt_VXcua6-txq", "hard", "Chronology and analysis vocabulary is the base of change/continuity"),
    ("anc_nile", "mt_5qNMVZi3dQ", "hard", "The fall of Egyptian civilisation already asks why a state held together"),
    ("anc_polis", "mt_EHiM4_qg1R", "hard", "Inclusion and exclusion in Athens is the same question at 11-13"),
    ("anc_rome", "mt__o3TCmfomv", "hard", "The fall of the republic is the base narrative this topic analyses"),
    ("anc_belief", "mt_bhEuF-CCuY", "soft", "Sources on Ancient Egypt supply the evidence for belief and power"),
    ("med_feudal", "mt_8ShghTx0jd", "hard", "Magna Carta already shows obligations limiting a lord's power"),
    ("med_islam", "mt_eosO26KE-Z", "hard", "Medieval worlds beyond Europe is the base topic for this content"),
    ("med_crusade", "mt_eosO26KE-Z", "soft", "The same medieval-worlds frame carries the Crusades"),
    ("med_plague", "mt_Ik-WC2ARPf", "soft", "Medieval legacy is where the plague's long consequences first appear"),
    ("med_trade", "mt_UMOjbmLcbM", "hard", "Towns and trade at 9-11 is the base version of the commercial revival"),
    ("em_renaissance", "mt_rf23aL6KwH", "hard", "Printing press and Renaissance is the base topic this extends"),
    ("em_reform", "mt_rf23aL6KwH", "soft", "The same printing-and-Renaissance topic opens the Reformation"),
    ("em_columbian", "mt_n3ojDXoaqC", "soft", "How countries are interconnected is the geographic base for Atlantic exchange"),
    ("em_slave_trade", "mt_a0yi2vpoUn", "soft", "Changing rights in the 1900s extends back to who was counted as a person"),
    ("em_science", "mt_rf23aL6KwH", "soft", "The same print-and-Renaissance base carries new methods of inquiry"),
    ("mod_enlighten", "mt_QayfDN4rTB", "hard", "Federation and the constitution is the base case of ideas becoming institutions"),
    ("mod_industry", "mt_a0yi2vpoUn", "soft", "Changing rights is where industrial social change first shows"),
    ("mod_imperial", "mt_QayfDN4rTB", "soft", "Constitutional settlement is the base for later imperial politics"),
    ("mod_dictators", "mt_a0yi2vpoUn", "soft", "The rights story is the base line this topic breaks"),
    ("fam_local", "mt_wlhg-ivMh6", "hard", "How our community changed is the base local-history inquiry"),
    ("fam_migration", "mt_0O4mXv3asF", "soft", "My family and where we're from is where migration trails begin"),

    # --- 层内：提问与取源 ---
    ("qs_sources_choose", "qs_compelling", "hard", "Sources can only be chosen once the question is set"),
    ("qs_gather", "qs_sources_choose", "hard", "Gathering follows from knowing which sources could answer"),
    ("qs_contexts", "qs_compelling", "soft", "The context explains why this question is askable now"),
    ("qs_experts", "interp_compare", "soft", "Expert disagreement is visible once rival interpretations are compared"),

    # --- 层内：史料判读 ---
    ("src_corroborate", "src_sourcing", "hard", "Corroboration presupposes each source has been sourced"),
    ("src_limits", "src_corroborate", "hard", "Limits show up when sources are set against each other"),
    ("interp_compare", "src_limits", "hard", "Critiquing interpretations needs the limits of their evidence"),
    ("interp_sources_used", "src_limits", "soft", "Which sources an account used follows from judging evidence limits"),

    # --- 层内：语境与视角 ---
    ("ctx_time_place", "src_sourcing", "soft", "Reading a source in context begins with its own date and purpose"),
    ("persp_people", "ctx_time_place", "hard", "Perspective requires the event's own time and place"),
    ("persp_historian", "persp_people", "soft", "A historian's position is read the way any actor's position is read"),
    ("persp_present", "persp_historian", "hard", "Reading the present into the past follows from seeing the writer's position"),
    ("change_continuity", "ctx_time_place", "soft", "Change is measured against a context already established"),

    # --- 层内：变化、因果、论证 ---
    ("significance", "change_continuity", "soft", "Significance is a judgement about what changed and for whom"),
    ("cause_multi", "change_continuity", "hard", "Causal analysis starts from what actually changed"),
    ("cause_trigger", "cause_multi", "hard", "Sorting triggers from causes presupposes several causes"),
    ("arg_evidence", "cause_multi", "hard", "A causal argument is the backbone of a historical argument"),
    ("arg_evidence", "interp_compare", "soft", "An argument has to answer rival interpretations"),
    ("inquiry_extend", "qs_gather", "soft", "New questions come out of the sources already gathered"),

    # --- 层内：内容链 ---
    ("anc_polis", "ctx_time_place", "soft", "Citizenship is read in its own political context"),
    ("anc_rome", "change_continuity", "soft", "Republic to empire is a change/continuity case"),
    ("anc_belief", "persp_people", "soft", "Belief as legitimacy is a perspective question"),
    ("med_feudal", "ctx_time_place", "soft", "Obligations only make sense in their local conditions"),
    ("med_islam", "ctx_time_place", "soft", "Transfer of knowledge is explained by routes and patronage"),
    ("med_crusade", "cause_multi", "soft", "The Crusades are a multi-cause case"),
    ("med_plague", "cause_multi", "hard", "Plague outcomes are explained by interacting causes"),
    ("med_trade", "change_continuity", "soft", "Commercial revival is a change/continuity case"),
    ("em_renaissance", "cause_multi", "soft", "Print and patronage are causes of a cultural shift"),
    ("em_reform", "cause_multi", "hard", "Reformation outcomes are a multi-cause problem"),
    ("em_columbian", "cause_multi", "soft", "Exchange consequences are analysed causally"),
    ("em_slave_trade", "cause_multi", "soft", "Interests sustaining the trade are causes"),
    ("em_science", "change_continuity", "soft", "Institutional change is measured as change and continuity"),
    ("mod_enlighten", "em_reform", "soft", "Confessional conflict is the earlier case of ideas and power"),
    ("mod_industry", "change_continuity", "hard", "Industrialisation is the central change/continuity case"),
    ("mod_imperial", "mod_industry", "hard", "Industrial capacity is a precondition of imperial expansion"),
    ("mod_ww1", "cause_trigger", "hard", "The July crisis is the classic trigger problem"),
    ("mod_dictators", "mod_ww1", "hard", "Interwar politics starts from the war's settlement"),
    ("mod_holocaust", "mod_dictators", "hard", "The Holocaust is analysed through the regime that organised it"),
    ("mod_coldwar", "mod_ww1", "hard", "The Cold War order grew out of the two wars"),
    ("mod_decolon", "mod_coldwar", "soft", "Decolonisation is read against the Cold War frame"),
    ("mod_global", "mod_coldwar", "soft", "Globalisation follows the order the Cold War left"),
    ("fam_migration", "fam_local", "soft", "Tracing a family's moves builds on local record work"),

    # --- 层内：内容之间真漏的链条（叶子分诊时补） ---
    ("anc_belief", "anc_nile", "soft", "Kingship joined the river's order to a sacred one"),
    ("anc_rome", "anc_polis", "soft", "Rome's republic was read through Greek political thought"),
    ("med_trade", "med_feudal", "hard", "Towns grew out of the manorial economy they gradually replaced"),
    ("med_trade", "med_crusade", "soft", "Crusade routes carried the trade that revived towns"),
    ("em_renaissance", "med_trade", "soft", "Urban commercial wealth paid for the Renaissance"),
    ("em_reform", "med_plague", "soft", "Post-plague labour grievance fed reform currents"),
    ("em_slave_trade", "em_columbian", "soft", "The Atlantic system began with the Columbian exchange"),
    ("mod_enlighten", "em_science", "hard", "Enlightenment argument built on the new natural philosophy"),
]

# ================================================================ Geography
GEO_TOPICS = [
    # ---------------- 地图与空间技能 ----------------
    ("geo_geotech", "PROCEDURAL", MS, "Geospatial Data and What It Can Show", 14, 15,
     ["D2.Geo.1.9-12"],
     "Use maps, satellite imagery and geographic data to display and analyse spatial patterns, and say what resolution and classification choices make visible or hide.",
     ["Choose a classification scheme and show how it changes the map's message",
      "Compare a satellite image with a land-use map of the same area"],
     "Can {{name}} make a map or read one, and say what its choices hide as well as show?"),

    ("geo_map_argument", "CONCEPTUAL", MS, "Maps as Arguments About Places", 15, 16,
     ["D2.Geo.2.9-12"],
     "Explain relationships between the location of places and regions and their political, cultural and economic environments, treating every map as an argument with a purpose.",
     ["Show how a border drawn one way changes who is inside a market",
      "Explain what a projection choice does to the reader's sense of size"],
     "Can {{name}} read a map as a claim about a place rather than as a neutral picture?"),

    ("geo_scale", "CONCEPTUAL", MS, "Spatial Patterns at Several Scales", 16, 17,
     ["D2.Geo.3.9-12"],
     "Use geographic data to analyse how a pattern changes with scale, distinguishing what is true of a neighbourhood, a region and a country at once.",
     ["Show a pattern that reverses when you zoom out",
      "Explain why national averages can mislead about a city"],
     "Can {{name}} show how a spatial pattern changes with scale instead of generalising from one level?"),

    ("geo_data_limits", "META", MS, "What Geographic Data Leaves Out", 16, 17,
     ["D2.Geo.1.9-12"],
     "Judge the limits of geospatial data: what is counted, at what resolution, by whom, and which people or activities disappear from the record altogether.",
     ["Name who is missing from an address-based dataset",
      "Explain how a coarse grid hides a neighbourhood"],
     "Can {{name}} say what a dataset cannot represent, not only what it measures?"),

    ("geo_projection", "CONCEPTUAL", MS, "Projection, Distortion and Choice", 15, 16,
     ["D2.Geo.2.9-12"],
     "Explain why flattening a globe distorts area, shape, distance or direction, and choose a projection for a purpose while stating what it distorts.",
     ["Show how one projection makes a continent look larger than it is",
      "Pick a projection for navigation and say what it preserves"],
     "Can {{name}} choose a projection for a purpose and name what it distorts?"),

    ("geo_fieldwork", "PROCEDURAL", MS, "Fieldwork and Local Spatial Evidence", 14, 15,
     ["D2.Geo.1.9-12"],
     "Collect and map local spatial evidence — land use, traffic, services — and turn observations into a map that another person could check.",
     ["Design a land-use survey a classmate could repeat",
      "Map a service gap and say what data would confirm it"],
     "Can {{name}} collect local evidence and map it so someone else could repeat the survey?"),

    # ---------------- 地方与环境 ----------------
    ("geo_regional", "CONCEPTUAL", PE, "Regional Identity and Environment", 15, 16,
     ["D2.Geo.5.9-12"],
     "Analyse how the environmental and cultural characteristics of a region shape its political, economic and social decisions, and how regional identity is used politically.",
     ["Show how a region's climate shapes its economic argument",
      "Explain how an identity claim is used to claim resources"],
     "Can {{name}} connect a region's environment to its politics without making the environment destiny?"),

    ("geo_urban", "CONCEPTUAL", PE, "Urbanisation and the Shape of Cities", 16, 17,
     ["D2.Geo.6.9-12"],
     "Evaluate how settlement growth changes environmental and cultural characteristics of places, including who is displaced and which land is converted.",
     ["Trace where a city's expansion put its new residents",
      "Name an environmental cost that falls on one district only"],
     "Can {{name}} evaluate urban growth by its uneven effects on land and people?"),

    ("geo_food", "CONCEPTUAL", PE, "Feeding Cities: Managed and Modified Environments", 15, 16,
     ["D2.Geo.6.9-12"],
     "Explain how cities are supplied by managed and modified environments near and far, and evaluate the environmental and social costs of that supply chain.",
     ["Trace one food from a modified environment to a city shelf",
      "Name the cost that is displaced to another region"],
     "Can {{name}} trace how a city is fed and say where the costs of that supply land?"),

    ("geo_migration", "CONCEPTUAL", PE, "Migration, Diffusion and Population Distribution", 16, 17,
     ["D2.Geo.7.9-12"],
     "Analyse how historical events and the diffusion of ideas, technologies and practices have shaped migration patterns and the distribution of population.",
     ["Connect a technology's spread to a migration route",
      "Explain why a population cluster sits where it does"],
     "Can {{name}} explain a migration pattern through diffusion and history rather than 'push and pull' labels?"),

    ("geo_climate", "CONCEPTUAL", PE, "Climate Variability and Settlement", 16, 17,
     ["D2.Geo.9.9-12"],
     "Evaluate how long-term climate variability has influenced migration, settlement and resource use, and how societies have adapted or failed to.",
     ["Show a settlement pattern that follows a rainfall boundary",
      "Explain an adaptation that stopped working when variability changed"],
     "Can {{name}} connect long-term climate patterns to where and how people settled?"),

    ("geo_deforest", "CONCEPTUAL", PE, "Deforestation and the Carbon Cycle", 16, 17,
     ["D2.Geo.4.9-12"],
     "Analyse the reciprocal influences between forest cover, land use and the carbon cycle, showing how a local land decision has consequences at a global scale.",
     ["Trace a land clearance to a change in carbon storage",
      "Show a feedback that makes the loss self-reinforcing"],
     "Can {{name}} follow a local forest decision through to a global system consequence?"),

    ("geo_water", "CONCEPTUAL", PE, "Transboundary Rivers and Water Scarcity", 17, 18,
     ["D2.Geo.11.9-12"],
     "Evaluate how scarcity of shared water shapes cooperation and conflict between states and users, and why upstream and downstream interests diverge.",
     ["Explain why an upstream dam is a different problem for each state",
      "Name an agreement that survived a change in supply"],
     "Can {{name}} explain a water dispute through the geography of upstream and downstream?"),

    ("geo_energy", "CONCEPTUAL", PE, "Energy Transition and Spatial Inequality", 17, 18,
     ["D2.Geo.8.9-12"],
     "Evaluate how economic activity and political decisions about energy create spatial patterns, including which regions gain infrastructure and which carry the extraction.",
     ["Map where extraction happens and where the power is used",
      "Explain a decision that concentrates cost in one region"],
     "Can {{name}} show how energy decisions distribute benefits and costs across regions?"),

    ("geo_population", "CONCEPTUAL", PE, "Population Structure and Physical Systems", 17, 18,
     ["D2.Geo.10.9-12"],
     "Evaluate how changes in physical systems influence human populations and how populations in turn modify those systems, using population structure as evidence.",
     ["Read a population pyramid for what it implies about past shocks",
      "Show a case where population change fed back into the environment"],
     "Can {{name}} use population structure as evidence about environment and history together?"),

    ("geo_disaster", "CONCEPTUAL", PE, "Hazards, Vulnerability and Global Supply Chains", 17, 18,
     ["D2.Geo.12.9-12"],
     "Evaluate the consequences of natural and human-made catastrophes for trade, politics and migration, distinguishing the hazard from the vulnerability that turns it into a disaster.",
     ["Show why the same hazard kills far more in one place",
      "Trace a distant disaster through a supply chain to a local price"],
     "Can {{name}} separate a hazard from the vulnerability that makes it a disaster?"),

    ("geo_globalize", "CONCEPTUAL", PE, "Globalisation, Trade and Uneven Development", 17, 18,
     ["D2.Geo.11.9-12"],
     "Evaluate how economic globalisation and competition for scarce resources produce both cooperation and conflict, and why the gains are distributed unevenly across places.",
     ["Show a trade rule that advantages one producing region",
      "Explain a resource competition that produced cooperation instead of conflict"],
     "Can {{name}} explain who gains from globalisation geographically, and where conflict comes from?"),

    ("geo_tourism", "CONCEPTUAL", PE, "Tourism and the Remaking of Places", 15, 16,
     ["D2.Geo.8.9-12"],
     "Evaluate how tourism as an economic activity reshapes places, including housing, labour and the version of local culture that gets performed for visitors.",
     ["Show how a rental market changes a neighbourhood",
      "Explain which local practices survive and which become performance"],
     "Can {{name}} evaluate tourism by what it does to a place, not only by what it earns?"),

    ("geo_political", "CONCEPTUAL", PE, "Borders, Sovereignty and Political Geography", 17, 18,
     ["D2.Geo.5.9-12"],
     "Analyse how borders are drawn, disputed and lived, and how territorial claims draw on environmental and cultural characteristics of a region.",
     ["Explain a border that cuts a cultural region in two",
      "Show how a physical feature is used to justify a claim"],
     "Can {{name}} explain a territorial claim through both its geography and its politics?"),
]

GEO_EDGES = [
    # --- 接缝 ---
    ("geo_geotech", "mt_eDaSAl6DwW", "hard", "Latitude and longitude is the base of every geospatial technique"),
    ("geo_map_argument", "mt_ejht12jhm2", "soft", "Grid references and directions are the base map-reading skill"),
    ("geo_scale", "mt_QVUW4olzHP", "hard", "Local, regional and state scales is exactly this topic's base"),
    ("geo_regional", "mt_lyxrFwNUqE", "soft", "Places in the Asia region is the base regional study"),
    ("geo_urban", "mt_ZY38c705Ce", "hard", "People shaping places is the base form of settlement change"),
    ("geo_migration", "mt_n3ojDXoaqC", "hard", "How countries are interconnected is the base of population movement"),
    ("geo_food", "mt_hoc__Jx3sa", "hard", "Managed environments for food is the base of this supply topic"),
    ("geo_water", "mt_9wfokahWw6", "soft", "Managing natural hazards is the base of resource pressure"),
    ("geo_political", "mt_wGoYDxnk6_", "hard", "Traditional and treaty territories is the base of territorial claims"),

    # --- 层内：技能链 ---
    ("geo_map_argument", "geo_geotech", "hard", "Reading a map as an argument needs the technique first"),
    ("geo_scale", "geo_map_argument", "hard", "Scale questions arise once maps are read as claims"),
    ("geo_projection", "geo_geotech", "soft", "Projection is the technical face of the same distortion question"),
    ("geo_data_limits", "geo_geotech", "hard", "Limits are judged after using the data"),
    ("geo_fieldwork", "geo_geotech", "soft", "Fieldwork applies the same data discipline locally"),

    # --- 层内：地方与环境 ---
    ("geo_regional", "geo_scale", "soft", "Regional identity is a scale question"),
    ("geo_urban", "geo_regional", "soft", "Cities are read as regions of a particular kind"),
    ("geo_food", "geo_urban", "soft", "Feeding a city is a consequence of its growth"),
    ("geo_migration", "geo_urban", "soft", "Migration shows up as urban growth first"),
    ("geo_climate", "geo_scale", "soft", "Climate patterns are read at several scales"),
    ("geo_deforest", "geo_climate", "soft", "Forest loss is analysed inside a climate system"),
    ("geo_energy", "geo_urban", "soft", "Energy geography is read through settlement and industry"),
    ("geo_population", "geo_migration", "hard", "Population structure presupposes migration and distribution"),
    ("geo_water", "geo_climate", "soft", "Scarcity is read against variability"),
    ("geo_disaster", "geo_water", "soft", "Hazard vulnerability extends resource pressure"),
    ("geo_globalize", "geo_energy", "soft", "Trade patterns follow energy and industry geography"),
    ("geo_political", "geo_regional", "hard", "Borders are read against regional identity"),
    ("geo_tourism", "geo_urban", "soft", "Tourism remakes places already shaped by growth"),
    ("geo_political", "geo_disaster", "soft", "Disaster response crosses the same borders politics draws"),

    # --- 层内：叶子分诊补的边 ---
    ("geo_data_limits", "geo_fieldwork", "soft", "Judging data limits builds on having collected some"),
    ("geo_disaster", "geo_population", "soft", "Population structure sets who is exposed to a hazard"),
    ("geo_globalize", "geo_water", "soft", "Resource competition is the sharp end of globalisation"),
]

TYPE_DEFAULT = "CONCEPTUAL"


def build(subject, prefix, topics_src, edges_src, topics_file, deps_file, title):
    ids = [t[0] for t in topics_src]
    assert len(ids) == len(set(ids)), "duplicate topic id in %s" % subject

    def full(i):
        return i if i.startswith("mt_") else prefix + i

    indeg = {full(t[0]): 0 for t in topics_src}
    for t, p, s, r in edges_src:
        if not p.startswith("mt_") or p.startswith("mtx_"):
            indeg[full(t)] += 1
    n = len(topics_src)

    topics = []
    for (tid, typ, dom, name, a0, a1, codes, desc, ev, prompt) in topics_src:
        topics.append({
            "id": full(tid),
            "type": typ if typ else TYPE_DEFAULT,
            "subject": subject,
            "domain": dom,
            "name": name,
            "description": desc,
            "centrality": round(indeg[full(tid)] / (n - 1), 4),
            "evidence": ev,
            "assessmentPrompt": prompt,
            "standards": [c if ":" in c else "c3-social-studies:" + c for c in codes],
            "ageRangeStart": a0,
            "ageRangeEnd": a1,
        })

    deps = [{"topicId": full(t), "prerequisiteId": full(p), "strength": s, "reason": r}
            for t, p, s, r in edges_src]

    os.makedirs(OUT, exist_ok=True)
    tp = {
        "version": "hs-v1",
        "note": "%s 的高中扩展层（%s，Grade 9-12）。字段与 os-taxonomy v1 的 topics.json 同构；"
                "id 用 %s 前缀；domain 只复用上游既有域；每条主题至少认领 1 个 C3 9-12 码。"
                "生成脚本 scripts/author_marble_hs_social.py，校验 scripts/validate_marble_hs.py。"
                % (subject, title, prefix),
        "base": {
            "repo": "https://github.com/withmarbleapp/os-taxonomy",
            "file": "data/topics.json",
            "sha256": BASE_SHA,
            "topicCount": BASE_COUNT,
            "edgeCount": BASE_EDGES,
        },
        "topicCount": len(topics),
        "topics": topics,
    }
    dp = {
        "version": "hs-v1",
        "note": "%s 扩展层先修边。指向 mt_ 的边是接缝，指向 %s 的边是层内边。" % (subject, prefix),
        "baseSha256": BASE_SHA,
        "edgeCount": len(deps),
        "dependencies": deps,
    }
    for payload, name in ((tp, topics_file), (dp, deps_file)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print("%-10s topics %3d -> %s" % (subject, len(topics), topics_file))
    print("%-10s edges  %3d -> %s" % (subject, len(deps), deps_file))


def main():
    build("History", "mtx_hist_", HIST_TOPICS, HIST_EDGES,
          "topics_hs_history.json", "dependencies_hs_history.json", "History")
    build("Geography", "mtx_geo_", GEO_TOPICS, GEO_EDGES,
          "topics_hs_geography.json", "dependencies_hs_geography.json", "Geography")


if __name__ == "__main__":
    main()
