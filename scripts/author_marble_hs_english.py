# -*- coding: utf-8 -*-
"""Marble 高中扩展层（English · Grade 9-12）的编写账本。

与 scripts/author_marble_hs.py 同一习惯：内容以紧凑条目写在这里，一次生成
  data/marble_hs/topics_hs_english.json
  data/marble_hs/dependencies_hs_english.json
生成物才是页面与闸门读取的权威文件；本脚本只负责「写下来」和「算 centrality」。

口径（见 docs/marble-hs-english.md）：
  1. 字段与 Marble os-taxonomy v1 的 topics.json 完全同构，一个不多一个不少；
     subject 一律 English。
  2. id 一律 mtx_en_ 前缀，与 base 的 mt_、数学层的 mtx_ 都不冲突；base 不改。
  3. domain 复用 Marble 英语既有 9 个域里的 6 个（Reading Comprehension /
     Writing Composition / Grammar & Punctuation / Vocabulary /
     Speaking & Listening / English Thinking），不新造域。
  4. 每条主题至少认领 1 个真实锚点：CCSS ELA 9-12 码（ccss-ela，池内 230 条，
     只认 gradeLevel 为 9-10 或 11-12 的条目）。英语是 Marble 池里唯一
     「高中段课标充足」的科目，所以不需要像数学那样另建预科锚点池。
  5. 年龄轴：G9=14-15 / G10=15-16 / G11=16-17 / G12=17-18。
  6. 每个根话题（无扩展到扩展的先修边）必须有一条指回 base 的边，保证图不断头。
  7. 阅读类按「同一技能的两个学段」各立一条（9-10 与 11-12），这正是 CCSS
     两条平行条目的结构，也让 14→16 岁的进阶在图上是真实的前置边。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "marble_hs")
BASE_SHA = "f81676d305ecdaaff44e958747dc454c225debd431ecfd6a56c88ba0e12cf63e"
BASE_COUNT = 1810
BASE_EDGES = 3796

RC = "Reading Comprehension"
WC = "Writing Composition"
GP = "Grammar & Punctuation"
VO = "Vocabulary"
SL = "Speaking & Listening"
ET = "English Thinking"

# ---------------------------------------------------------------- 主题条目
# (id, type, domain, name, age_start, age_end, codes, description, evidence, prompt)
TOPICS = [
    # ===================== Reading Comprehension · Literature 9-10 =====================
    ("lit_evidence", "CONCEPTUAL", RC, "Textual Evidence in Literary Analysis", 14, 15,
     ["RL.9-10.1"],
     "Quote and paraphrase the strongest evidence in a literary text and explain how it supports an explicit analysis of character, setting or theme, including which inference it makes possible.",
     ["Cite the two lines that show the narrator's fear, then say what each line proves",
      "Separate what the text says outright from what you inferred from that evidence"],
     "When {{name}} answers a question about a story, do they point to the exact lines that support the answer and explain how the lines prove it?"),

    ("lit_theme", "CONCEPTUAL", RC, "Theme Development and Objective Summary", 14, 15,
     ["RL.9-10.2"],
     "Track how a theme emerges and is shaped over the whole text, and produce an objective summary that keeps the plot's causal chain without inserting personal judgement.",
     ["Show where the theme of loyalty first appears, then how the ending changes it",
      "Write a summary of the chapter that reports events without evaluating them"],
     "Can {{name}} show how a theme builds across a whole text, and summarise it without turning the summary into an opinion?"),

    ("lit_character", "CONCEPTUAL", RC, "Complex Characters and Their Motivations", 14, 15,
     ["RL.9-10.3"],
     "Analyse how a complex character's motives, contradictions and choices drive the plot and advance the theme, rather than treating a character as a single labelled trait.",
     ["Explain why a character acts against their own stated values and what that reveals",
      "Trace how one decision changes the conflict in the next chapter"],
     "Does {{name}} explain characters through their conflicting motives and choices, instead of calling them simply kind or cruel?"),

    ("lit_language", "CONCEPTUAL", RC, "Connotation and Cumulative Language Impact", 14, 15,
     ["RL.9-10.4"],
     "Explain how specific word choices carry connotation and how they accumulate across a passage to set tone and mood, distinguishing the dictionary meaning from the emotional one.",
     ["Compare the effect of calling a house shabby rather than worn",
      "Show how three repeated words build the mood of a scene"],
     "Can {{name}} say why the author chose this word rather than a neutral synonym, and what the accumulation of such words does to the mood?"),

    ("lit_structure", "CONCEPTUAL", RC, "Structural Choices in Fiction and Drama", 14, 15,
     ["RL.9-10.5"],
     "Analyse how the order of events, scene breaks, acts and parallel scenes create effects such as suspense, mystery or tension, and explain what changes if the order changes.",
     ["Explain what a flashback reveals that chronological order could not",
      "Say why a playwright places the argument before the confession"],
     "Does {{name}} explain why the text is arranged this way, and what would be lost if the scenes were reordered?"),

    ("lit_pov", "CONCEPTUAL", RC, "Point of View and Cultural Experience", 14, 15,
     ["RL.9-10.6"],
     "Analyse how the narrator's or speaker's point of view and cultural background shape what the reader is told, what is distorted and what is left out.",
     ["Show what a child narrator cannot report that an adult narrator would",
      "Compare the same event told from two characters' positions"],
     "Can {{name}} explain how the narrator's position and background change the story we are told, not just who is speaking?"),

    ("lit_medium", "CONCEPTUAL", RC, "Text and Adaptation Across Media", 15, 16,
     ["RL.9-10.7"],
     "Compare a written text with a film, stage or audio version of it, analysing what each medium can show and what each has to cut, invent or compress.",
     ["Explain what the film shows through a silent shot that the novel states in a sentence",
      "Name one thing the adaptation loses and one thing it gains"],
     "When {{name}} compares a book with its film, do they talk about what each medium can do rather than only which was better?"),

    ("lit_source", "META", RC, "Allusions and Source Material", 15, 16,
     ["RL.9-10.9"],
     "Recognise how a modern text draws on older source material — myth, scripture, history, an earlier literary work — and explain what the allusion adds to meaning.",
     ["Identify which myth a scene repeats and what the repetition changes",
      "Show how a title's biblical echo colours the whole story"],
     "Does {{name}} notice when a text is echoing an older story, and explain what that echo adds rather than just spotting the reference?"),

    ("lit_band", "META", RC, "Reading Literature at Grade 9-10 Complexity", 15, 16,
     ["RL.9-10.10"],
     "Read and comprehend literature at the grades 9-10 text-complexity band, including texts that need scaffolding, sustained over a whole work rather than extracts.",
     ["Finish a grade-band novel and discuss how its subplots resolve",
      "Read a nineteenth-century story with brief support and recount its argument"],
     "Can {{name}} carry a full grade-9-10 complexity literary text to the end and discuss it without someone explaining each chapter?"),

    # ===================== Reading Comprehension · Literature 11-12 =====================
    ("lit_evidence_adv", "PROCEDURAL", RC, "Evidence and What a Text Leaves Open", 16, 17,
     ["RL.11-12.1"],
     "Cite strong and thorough evidence, including where the text is deliberately ambiguous, and explain what the evidence establishes and what it leaves uncertain.",
     ["Show which evidence settles the question and which keeps two readings alive",
      "Quote the line that refuses to explain the character's motive"],
     "Does {{name}}'s evidence cover the ambiguous parts of a text instead of only the lines that fit their first reading?"),

    ("lit_theme_adv", "CONCEPTUAL", RC, "Multiple Themes and Their Interaction", 16, 17,
     ["RL.11-12.2"],
     "Analyse how two or more themes work against each other in one text, and summarise the whole work objectively, including how the themes are resolved or left unresolved.",
     ["Show how the theme of ambition is undercut by the theme of duty",
      "Summarise the work so both themes appear in the summary"],
     "Can {{name}} show two themes interacting rather than naming one, and summarise a work without flattening that tension?"),

    ("lit_choices_adv", "CONCEPTUAL", RC, "Impact of Author's Choices on Character and Plot", 16, 17,
     ["RL.11-12.3"],
     "Analyse the impact of the author's choices about how to develop characters, structure plot and use time, and explain why those choices matter for meaning.",
     ["Explain why the author withholds a death until the final page",
      "Show what a minor character's single scene contributes to the ending"],
     "Does {{name}} explain the effect of a structural choice rather than only describing what happens?"),

    ("lit_words_adv", "CONCEPTUAL", RC, "Ambiguous and Fresh Language", 16, 17,
     ["RL.11-12.4"],
     "Analyse how word meanings can be multiple or deliberately fresh, and how figurative language and connotation shape tone, including where the ambiguity is the point.",
     ["Show a word that carries two meanings at once and what both add",
      "Explain how a surprising metaphor changes how the next stanza reads"],
     "Can {{name}} hold two possible meanings of a word open, and say what the ambiguity itself contributes?"),

    ("lit_structure_adv", "CONCEPTUAL", RC, "Whole-Work Structure and Its Effects", 16, 17,
     ["RL.11-12.5"],
     "Analyse how the structure of a whole work — framing, in medias res, multiple timelines, chapter architecture — creates effects such as tension, mystery or distance.",
     ["Explain why the novel opens at the end and returns to the beginning",
      "Show how alternating narrators withhold the key fact"],
     "Does {{name}} analyse the architecture of the whole work, not only the order of scenes in one chapter?"),

    ("lit_irony_adv", "CONCEPTUAL", RC, "Satire, Irony and Understatement", 16, 17,
     ["RL.11-12.6"],
     "Analyse how satire, irony, sarcasm and understatement work, distinguishing what the speaker says from what the text means and locating the target of the satire.",
     ["Explain what an understated sentence condemns and who is being mocked",
      "Show how an unreliable praise of a character exposes that character"],
     "Can {{name}} explain what an ironic passage actually means, who or what it attacks, and how the reader is meant to know?"),

    ("lit_readings_adv", "META", RC, "Multiple Interpretations Across Adaptations", 17, 18,
     ["RL.11-12.7"],
     "Analyse how several interpretations of one work — different productions, translations or adaptations — each make different choices, and evaluate what those choices reveal about the source.",
     ["Compare two productions' treatment of the same soliloquy",
      "Show what one adaptation must invent to make the source legible today"],
     "Can {{name}} compare two interpretations of the same work and say what each one reveals or hides in the source?"),

    ("lit_tradition_adv", "META", RC, "Foundational Works of American Literature", 17, 18,
     ["RL.11-12.9"],
     "Show how two or more works from the same period of American literature treat similar themes or topics, and how later works answer earlier ones.",
     ["Compare how two nineteenth-century writers treat the same river",
      "Show a twentieth-century novel answering a seventeenth-century sermon"],
     "Does {{name}} read a work as part of a tradition, showing what it inherits and what it argues against?"),

    ("lit_band_adv", "META", RC, "Reading Literature at Grade 11-12 Complexity", 17, 18,
     ["RL.11-12.10"],
     "Read and comprehend literature at the grades 11-12 complexity band, including pre-twentieth-century texts, independently and at length.",
     ["Read an eighteenth-century novel's opening chapters and follow the satire",
      "Finish a grade-band play and discuss how its ending revises the opening"],
     "Can {{name}} read a grade-11-12 complexity text independently, including older language, and still discuss how it works?"),

    # ===================== Reading Comprehension · Informational 9-10 =====================
    ("info_evidence", "PROCEDURAL", RC, "Citing Evidence in Informational Text", 14, 15,
     ["RI.9-10.1"],
     "Cite the strongest textual evidence for an explicit analysis of an informational text, and distinguish what the text states directly from what can only be inferred.",
     ["Underline the sentence that proves the claim and the one that only suggests it",
      "Paraphrase a paragraph as evidence rather than quoting it whole"],
     "When {{name}} makes a point about an article, do they quote or paraphrase the exact passage and explain how it proves the point?"),

    ("info_central", "CONCEPTUAL", RC, "Central Idea and Objective Summary", 14, 15,
     ["RI.9-10.2"],
     "Determine two or more central ideas of an informational text and produce an objective summary that shows how they develop and connect, without importing opinion.",
     ["Trace one central idea from the introduction to the conclusion",
      "Write a summary that keeps both central ideas and drops the examples"],
     "Can {{name}} name the central ideas of an article and summarise how they develop, keeping their own opinion out of it?"),

    ("info_unfold", "CONCEPTUAL", RC, "How an Author Unfolds an Analysis", 14, 15,
     ["RI.9-10.3"],
     "Analyse how an author introduces, develops and refines an analysis or a series of ideas, including how one point prepares the next.",
     ["Show where the argument first names its claim and where it narrows it",
      "Explain why the example appears before rather than after the definition"],
     "Does {{name}} explain the order in which an author builds an argument, not just list the points made?"),

    ("info_words", "CONCEPTUAL", RC, "Word Choice and Tone in Nonfiction", 15, 16,
     ["RI.9-10.4"],
     "Analyse how an author's word choices shape meaning and tone in an informational text, and how a neutral substitute would change the reader's response.",
     ["Replace one loaded term with a neutral one and describe the change",
      "Identify the tone of a policy paragraph from its verbs"],
     "Can {{name}} show how a nonfiction author's words set the tone, rather than only saying the tone is serious?"),

    ("info_structure", "CONCEPTUAL", RC, "Structure of an Argument", 15, 16,
     ["RI.9-10.5"],
     "Analyse how an author's choices about structure — order of points, headings, comparison, concession — make the argument clearer, more persuasive or more evasive.",
     ["Explain why the counterargument is placed before the conclusion",
      "Show what a comparison structure lets the author avoid stating"],
     "Does {{name}} explain what an argument's structure is doing for the reader, not only which sections it has?"),

    ("info_rhetoric", "CONCEPTUAL", RC, "Rhetorical Appeals and Author's Purpose", 15, 16,
     ["RI.9-10.6"],
     "Determine an author's point of view and purpose, and analyse how rhetoric — appeals to logic, character and emotion — advances that purpose for a particular audience.",
     ["Identify the audience implied by one paragraph and the appeal chosen for it",
      "Show how an anecdote does work that a statistic could not"],
     "Can {{name}} say who the text is written for, what it wants them to do, and which appeal is doing the persuading?"),

    ("info_medium", "PROCEDURAL", RC, "Comparing Accounts Across Media", 15, 16,
     ["RI.9-10.7"],
     "Analyse accounts of one subject presented in different media — print, video, graphic, data — and identify what each medium emphasises, omits or makes easier to believe.",
     ["Compare a news report with the same event's video segment",
      "Show what a chart emphasises that the article's text plays down"],
     "When {{name}} meets the same story in two media, do they notice what each version emphasises or leaves out?"),

    ("info_argument", "PROCEDURAL", RC, "Evaluating Arguments and Fallacious Reasoning", 15, 16,
     ["RI.9-10.8"],
     "Delineate an argument's claim, reasons and evidence, judge whether the reasoning is valid and the evidence relevant and sufficient, and name fallacies when they appear.",
     ["Test whether the evidence offered actually supports the stated reason",
      "Name the fallacy in an appeal to popularity and say why it fails"],
     "Can {{name}} separate an argument's claim from its evidence and say precisely where the reasoning breaks?"),

    ("info_docs", "META", RC, "Foundational U.S. Documents, Grades 9-10", 16, 17,
     ["RI.9-10.9"],
     "Analyse how a foundational U.S. document treats themes and concepts also found in later texts — liberty, consent, equality — and how the later text reworks the earlier one.",
     ["Compare how two documents use the word consent",
      "Show what a later speech borrows from a founding text and what it changes"],
     "Can {{name}} show how a later text takes up a founding document's ideas and changes their meaning?"),

    ("info_band", "META", RC, "Reading Nonfiction at Grade 9-10 Complexity", 15, 16,
     ["RI.9-10.10"],
     "Read and comprehend literary nonfiction at the grades 9-10 complexity band independently, including texts with technical vocabulary or unfamiliar contexts.",
     ["Read a long-form essay and reconstruct its argument unaided",
      "Work through a report with data and unfamiliar terms and explain its claim"],
     "Can {{name}} finish a grade-band nonfiction text with unfamiliar vocabulary and still state its argument?"),

    # ===================== Reading Comprehension · Informational 11-12 =====================
    ("info_evidence_adv", "PROCEDURAL", RC, "Evidence in Complex Nonfiction", 16, 17,
     ["RI.11-12.1"],
     "Cite strong and thorough textual evidence in complex nonfiction, noting where the text leaves matters uncertain and what further evidence would be needed.",
     ["Identify the claim the evidence supports and the gap it leaves",
      "Distinguish what the report establishes from what it merely suggests"],
     "Does {{name}}'s evidence cover the uncertain parts of a complex text, and can they say what is still unproven?"),

    ("info_central_adv", "CONCEPTUAL", RC, "Central Ideas in Complex Nonfiction", 16, 17,
     ["RI.11-12.2"],
     "Determine two or more central ideas of a complex nonfiction text and analyse how they develop and interact, producing an objective summary of the whole.",
     ["Show how a second central idea qualifies the first",
      "Summarise a long essay so both ideas and their relation survive"],
     "Can {{name}} hold two central ideas together in a summary and show how they interact?"),

    ("info_unfold_adv", "CONCEPTUAL", RC, "Development of an Argument at Grade 11-12", 16, 17,
     ["RI.11-12.3"],
     "Analyse a complex set of ideas or sequence of events, explaining how specific individuals, ideas or events interact and develop across the text.",
     ["Trace how one decision produces three later consequences",
      "Show how two ideas in the text are in tension rather than in sequence"],
     "Does {{name}} analyse how ideas interact and develop across a text, not just the order they appear in?"),

    ("info_words_adv", "CONCEPTUAL", RC, "Precise Meaning and Tone at Grade 11-12", 16, 17,
     ["RI.11-12.4"],
     "Determine the meaning of words and phrases as used in a complex text, including figurative, connotative and technical senses, and analyse how word choice shapes tone and argument.",
     ["Show how a technical term is being used loosely and why that matters",
      "Explain how one adjective sets the tone of a whole paragraph"],
     "Can {{name}} explain a word's precise work in a complex text, including where the author uses it loosely or figuratively?"),

    ("info_structure_adv", "CONCEPTUAL", RC, "Structural Effectiveness in Complex Nonfiction", 17, 18,
     ["RI.11-12.5"],
     "Analyse and evaluate the effectiveness of the structure an author uses in a complex exposition or argument, including whether the structure makes the reasoning easier or harder to check.",
     ["Judge whether the report's structure hides a weak link",
      "Explain why an essay saves its concession for the last section"],
     "Can {{name}} judge whether a complex text's structure serves the argument, not only describe the structure?"),

    ("info_rhetoric_adv", "CONCEPTUAL", RC, "Rhetorical Features of Public Argument", 17, 18,
     ["RI.11-12.6"],
     "Determine an author's point of view and analyse the rhetorical features — appeals, framing, persona, conceded points — used to make that view persuasive for a specific audience.",
     ["Show how the speaker builds authority before the controversial claim",
      "Explain what an audience is invited to assume and not examine"],
     "Can {{name}} show how a public argument constructs its authority and what it asks the audience not to question?"),

    ("info_sources_adv", "PROCEDURAL", RC, "Integrating Multiple Information Sources", 17, 18,
     ["RI.11-12.7"],
     "Integrate and evaluate multiple sources of information presented in different media or formats, in order to address a question or solve a problem.",
     ["Combine a dataset, a report and an interview into one answer",
      "Show where two sources conflict and which to trust"],
     "When {{name}} answers a question from several sources, do they integrate them and resolve conflicts rather than quote each in turn?"),

    ("info_premises_adv", "PROCEDURAL", RC, "Premises, Purposes and Evidence Sufficiency", 17, 18,
     ["RI.11-12.8"],
     "Evaluate an author's premises, purposes and argument, including whether the evidence is sufficient, whether the reasoning is sound and whether unstated assumptions are acceptable.",
     ["Name the unstated premise a proposal depends on",
      "Test whether the sample offered could support the general claim"],
     "Can {{name}} surface an argument's unstated assumptions and judge whether its evidence could carry the claim?"),

    ("info_docs_adv", "META", RC, "17th-19th Century U.S. Documents", 17, 18,
     ["RI.11-12.9"],
     "Analyse seventeenth-, eighteenth- and nineteenth-century foundational U.S. documents of historical and literary significance, including their premises, purposes and rhetorical features.",
     ["Compare how two documents argue from nature and from history",
      "Show what a document's rhetoric assumes about who counts as a citizen"],
     "Can {{name}} read an early U.S. document for its premises and rhetoric, not only for its stated ideals?"),

    ("info_band_adv", "META", RC, "Reading Nonfiction at Grade 11-12 Complexity", 17, 18,
     ["RI.11-12.10"],
     "Read and comprehend literary nonfiction at the grades 11-12 complexity band independently, including dense argument, technical material and unfamiliar historical context.",
     ["Read a long argument with statistics and reconstruct its logic",
      "Finish a grade-band essay collection and compare its positions"],
     "Can {{name}} read grade-11-12 complexity nonfiction independently and still explain how the argument holds together?"),

    # ===================== Writing Composition 9-10 =====================
    ("w_arg_claim", "CONCEPTUAL", WC, "Argument Writing: Claim and Counterclaim", 14, 15,
     ["W.9-10.1", "W.9-10.1.a"],
     "Write an argument that introduces a precise, knowledgeable claim, distinguishes it from a counterclaim, and organises reasons and evidence so the reader can follow the case.",
     ["Draft a thesis that a reasonable person could disagree with",
      "State the opposing case in one sentence without weakening it"],
     "Does {{name}}'s essay state a claim that can be disputed, and set it clearly against the counterclaim?"),

    ("w_arg_evidence", "PROCEDURAL", WC, "Argument Writing: Evidence and Cohesion", 15, 16,
     ["W.9-10.1.b", "W.9-10.1.c"],
     "Develop claims and counterclaims fairly, supplying evidence for each, and use words, phrases and clauses to link the major sections and clarify the relationships between reasons.",
     ["Give the strongest evidence to the counterclaim before answering it",
      "Link two paragraphs so the reader sees the contrast, not just a new topic"],
     "Can {{name}} give real evidence to the other side and then connect their own reasons so the argument reads as one case?"),

    ("w_arg_style", "CONCEPTUAL", WC, "Argument Writing: Stance and Conclusion", 15, 16,
     ["W.9-10.1.d", "W.9-10.1.e"],
     "Establish and maintain a formal style and objective tone while attending to the norms of the discipline, and write a concluding statement that follows from and supports the argument.",
     ["Remove emotive adjectives from a paragraph without losing force",
      "Write a conclusion that follows from the evidence instead of restating the claim"],
     "Does {{name}}'s argument keep an objective tone and end on a conclusion the evidence actually supports?"),

    ("w_explain", "CONCEPTUAL", WC, "Explanatory Writing: Introduction and Development", 14, 15,
     ["W.9-10.2", "W.9-10.2.a", "W.9-10.2.b"],
     "Write an informative or explanatory text that introduces the topic, organises complex ideas and concepts, and develops the subject with well-chosen facts, definitions and detail.",
     ["Open with a question the explanation will answer",
      "Choose the three facts that actually explain a process and cut the rest"],
     "Can {{name}} open an explanation so the reader knows the question, and develop it with facts that do explanatory work?"),

    ("w_explain_finish", "PROCEDURAL", WC, "Explanatory Writing: Precision and Finish", 15, 16,
     ["W.9-10.2.c", "W.9-10.2.d", "W.9-10.2.e", "W.9-10.2.f"],
     "Use appropriate and varied transitions, precise language and domain-specific vocabulary, a formal style, and a conclusion that follows from and supports the explanation.",
     ["Replace vague verbs with the precise term the subject uses",
      "Add a transition that shows cause rather than sequence"],
     "Does {{name}}'s explanation use precise terms and transitions that show how the parts relate, and end on a conclusion that fits?"),

    ("w_narrative", "REPRESENTATIONAL", WC, "Narrative Writing: Craft and Structure", 14, 15,
     ["W.9-10.3", "W.9-10.3.a", "W.9-10.3.b", "W.9-10.3.c", "W.9-10.3.d", "W.9-10.3.e"],
     "Write a narrative that engages the reader with a well-structured sequence, developed characters and a clear point of view, using techniques such as pacing, dialogue and reflection.",
     ["Enter a scene without explaining everything first",
      "Use one sentence of reflection to change how the ending reads"],
     "Does {{name}}'s narrative make deliberate choices about pacing, point of view and detail rather than reporting events?"),

    ("w_production", "PROCEDURAL", WC, "Writing Process: Audience, Revision and Publication", 15, 16,
     ["W.9-10.4", "W.9-10.5", "W.9-10.6", "W.9-10.10"],
     "Produce clear and coherent writing for a task, purpose and audience, develop and strengthen it through planning, revising and editing, and use technology to share and respond to it.",
     ["Rewrite the opening for a different audience without changing the claim",
      "Show the second draft's change and say what problem it fixed"],
     "Can {{name}} name their audience, revise for that audience, and show what a second draft improved?"),

    ("w_research", "PROCEDURAL", WC, "Short Research Projects", 16, 17,
     ["W.9-10.7", "W.9-10.8"],
     "Conduct short research projects to answer a question, narrow or broaden the inquiry when needed, and gather, assess and integrate sources while avoiding plagiarism.",
     ["Turn a broad topic into a question that one project can answer",
      "Judge whether a source is credible before using it"],
     "Can {{name}} shape a research question, judge its sources, and use them without copying?"),

    ("w_evidence_draw", "PROCEDURAL", WC, "Drawing Evidence from Literary and Informational Texts", 16, 17,
     ["W.9-10.9", "W.9-10.9.a", "W.9-10.9.b"],
     "Draw evidence from literary and informational texts to support analysis, reflection and research, applying the reading standards to what is written about texts.",
     ["Support an interpretation with two quotations from different chapters",
      "Use a document's own words to argue about its purpose"],
     "Does {{name}} build written analysis on quoted evidence from the text rather than on summary or opinion?"),

    # ===================== Writing Composition 11-12 =====================
    ("w_arg_adv", "CONCEPTUAL", WC, "Advanced Argument Writing", 16, 17,
     ["W.11-12.1", "W.11-12.1.a", "W.11-12.1.b", "W.11-12.1.c", "W.11-12.1.d", "W.11-12.1.e"],
     "Write arguments with precise claims, a clear organisation that establishes relationships between claims, counterclaims, reasons and evidence, and a style and conclusion fitted to the audience.",
     ["Sequence a counterclaim so answering it strengthens the case",
      "Choose appeals that suit a sceptical rather than a sympathetic reader"],
     "Does {{name}}'s argument organise claims, counterclaims and evidence into a structure built for a specific audience?"),

    ("w_explain_adv", "CONCEPTUAL", WC, "Advanced Explanatory Writing", 16, 17,
     ["W.11-12.2", "W.11-12.2.a", "W.11-12.2.b", "W.11-12.2.c", "W.11-12.2.d", "W.11-12.2.e", "W.11-12.2.f"],
     "Write informative texts that introduce a complex topic, organise it so each element builds on the last, use precise and domain-specific language, and end with a conclusion that follows from the explanation.",
     ["Order three causes so each one explains the next",
      "Define a term once and then use it without redefining"],
     "Does {{name}}'s explanation build a complex topic step by step, with terminology used precisely and consistently?"),

    ("w_narrative_adv", "REPRESENTATIONAL", WC, "Advanced Narrative Writing", 17, 18,
     ["W.11-12.3", "W.11-12.3.a", "W.11-12.3.b", "W.11-12.3.c", "W.11-12.3.d", "W.11-12.3.e"],
     "Write narratives that develop real or imagined experience with engaging detail, controlled structure, shifting time and point of view, and a resolution that reflects on what the events mean.",
     ["Begin in the middle of the conflict and reveal the cause later",
      "Use a change of tense to mark what the narrator now understands"],
     "Does {{name}}'s narrative show deliberate control of time, point of view and reflection rather than a straight recount?"),

    ("w_production_adv", "PROCEDURAL", WC, "Advanced Writing Process and Publication", 17, 18,
     ["W.11-12.4", "W.11-12.5", "W.11-12.6"],
     "Produce and strengthen writing for a range of tasks, purposes and audiences, using revision focused on what matters most and technology to publish, respond and collaborate.",
     ["Decide which single weakness in a draft is worth a full rewrite",
      "Use a shared draft to give and act on specific comments"],
     "Can {{name}} decide what to revise first, and use feedback and tools to carry the draft to publication?"),

    ("w_research_adv", "PROCEDURAL", WC, "Extended Research and Synthesis", 17, 18,
     ["W.11-12.7", "W.11-12.8", "W.11-12.9", "W.11-12.9.a", "W.11-12.9.b"],
     "Conduct sustained research to answer a question or solve a problem, synthesise multiple sources without losing their differences, and draw evidence from literary and informational texts.",
     ["Synthesise three sources that disagree without flattening the disagreement",
      "Show where two studies' methods explain their different findings"],
     "When {{name}} researches, do they synthesise sources rather than summarise them one after another?"),

    ("w_range_adv", "META", WC, "Writing Across a Range of Tasks", 17, 18,
     ["W.11-12.10"],
     "Write routinely over extended and shorter time frames for a range of tasks, purposes and audiences, showing control across argument, explanation, narrative and reflection.",
     ["Produce a timed argument and a considered essay on the same question",
      "Keep a piece of writing in one mode without drifting into another"],
     "Can {{name}} write well in several modes and time frames, not only in the one they prefer?"),

    # ===================== Grammar & Punctuation =====================
    ("g_grammar", "CONCEPTUAL", GP, "Grammar for Precise Meaning", 14, 15,
     ["L.9-10.1", "L.9-10.1a", "L.9-10.1b"],
     "Use parallel structure and phrases and clauses to add variety and interest to writing, and explain how a grammatical choice changes what a sentence means.",
     ["Rewrite a list so all its items are parallel",
      "Turn a string of short sentences into one sentence with a subordinate clause and say what changed"],
     "Can {{name}} use parallel structure and clauses deliberately, and say what a grammatical choice does to meaning?"),

    ("g_punct", "PROCEDURAL", GP, "Punctuation for Clarity", 14, 15,
     ["L.9-10.2", "L.9-10.2a", "L.9-10.2b", "L.9-10.2c"],
     "Use semicolons, colons and correct spelling conventions to link clauses and present material, and explain the difference in meaning each mark creates.",
     ["Join two related clauses with a semicolon and with a colon; compare",
      "Correct a sentence where a comma splice hides the relationship"],
     "Does {{name}} choose a semicolon or colon for the relationship it signals, not just to avoid a full stop?"),

    ("g_style", "META", GP, "Language, Style and Effect", 15, 16,
     ["L.9-10.3", "L.9-10.3a"],
     "Apply knowledge of language to understand how language functions in different contexts, and write and edit so that style suits purpose and audience.",
     ["Rewrite a formal paragraph for a peer audience and name what changed",
      "Explain why a fragment is effective in an advertisement but not in a report"],
     "Can {{name}} change their style for a purpose and explain what they changed and why?"),

    ("g_grammar_adv", "CONCEPTUAL", GP, "Usage as Convention", 16, 17,
     ["L.11-12.1", "L.11-12.1a", "L.11-12.1b"],
     "Apply the understanding that usage is a matter of convention and can change, resolve contested usage by consulting references, and use grammar to convey specific meaning.",
     ["Show a usage rule that has changed within a century",
      "Resolve a disputed comma rule by checking two references"],
     "Can {{name}} treat a usage dispute as a question about convention, and find out what the references actually say?"),

    ("g_punct_adv", "PROCEDURAL", GP, "Advanced Conventions: Hyphenation and Spelling", 16, 17,
     ["L.11-12.2", "L.11-12.2a", "L.11-12.2b"],
     "Observe hyphenation conventions and spell correctly, including in the kind of technical and borrowed vocabulary that appears in academic writing.",
     ["Hyphenate a compound modifier correctly and explain the rule",
      "Check the spelling of three borrowed terms used in an essay"],
     "Does {{name}} apply hyphenation and spelling conventions reliably in academic vocabulary?"),

    ("g_style_adv", "META", GP, "Syntax and Effect at Grade 11-12", 17, 18,
     ["L.11-12.3", "L.11-12.3a"],
     "Apply knowledge of syntax to understand how language functions in different contexts, and vary syntax for effect in writing, including for emphasis and rhythm.",
     ["Rewrite a paragraph so the key claim lands in the shortest sentence",
      "Explain what a deliberately inverted sentence does for emphasis"],
     "Can {{name}} vary sentence structure for effect and explain why that variation works?"),

    # ===================== Vocabulary =====================
    ("v_context", "PROCEDURAL", VO, "Determining Word Meaning from Context", 14, 15,
     ["L.9-10.4", "L.9-10.4a", "L.9-10.4b", "L.9-10.4c", "L.9-10.4d"],
     "Use context, word patterns and reference materials to determine and verify the meaning of unknown and multiple-meaning words, and check the meaning that actually fits the passage.",
     ["Infer a word's meaning from its contrast with the next clause",
      "Verify a guessed meaning in a dictionary and confirm it fits the sentence"],
     "When {{name}} meets an unknown word, do they infer, check and then confirm the meaning fits the passage?"),

    ("v_figurative", "CONCEPTUAL", VO, "Figurative Language and Connotation", 15, 16,
     ["L.9-10.5", "L.9-10.5a", "L.9-10.5b"],
     "Interpret figures of speech such as simile, metaphor and analogy, and analyse the connotative and denotative meanings of words to see how each shapes the text.",
     ["Explain what an analogy is claiming, not just what it compares",
      "Show how two near-synonyms differ in connotation in one sentence"],
     "Can {{name}} explain what a figure of speech claims and how a word's connotation changes the sentence?"),

    ("v_academic", "META", VO, "Academic and Domain Vocabulary", 15, 16,
     ["L.9-10.6"],
     "Acquire and use accurately general academic and domain-specific words and phrases, sufficient for reading, writing, speaking and listening at the college and career readiness level.",
     ["Use analyse, infer and evaluate correctly in a written response",
      "Explain a subject-specific term to someone outside the subject"],
     "Does {{name}} use academic words such as analyse and evaluate accurately in their own writing and speech?"),

    ("v_context_adv", "PROCEDURAL", VO, "Word Meaning in Complex Texts", 16, 17,
     ["L.11-12.4", "L.11-12.4a", "L.11-12.4b", "L.11-12.4c", "L.11-12.4d"],
     "Determine and clarify the meaning of unknown and multiple-meaning words in complex texts, using context, word patterns, reference materials and inference to settle on the intended sense.",
     ["Resolve a word with three dictionary senses using the passage's argument",
      "Use a root and suffix to predict a technical term's meaning"],
     "Can {{name}} settle which sense of a word a complex passage intends, and show the evidence?"),

    ("v_figurative_adv", "CONCEPTUAL", VO, "Figurative Language in Argument and Literature", 16, 17,
     ["L.11-12.5", "L.11-12.5a", "L.11-12.5b"],
     "Interpret figures of speech in context and analyse how an author's use of figurative language and connotation advances a purpose or a tone.",
     ["Explain how a metaphor in a political speech frames the issue",
      "Show how a euphemism changes what the reader feels"],
     "Can {{name}} show what a figure of speech is doing for the argument or the mood, not only name it?"),

    ("v_academic_adv", "META", VO, "Academic Vocabulary for College and Career", 17, 18,
     ["L.11-12.6"],
     "Acquire and use accurately general academic and domain-specific vocabulary at the college and career readiness level, demonstrating independence in gathering vocabulary knowledge.",
     ["Keep and use a personal list of terms from two subjects",
      "Choose between two near-synonyms for precision in an essay"],
     "Does {{name}} gather and use academic vocabulary independently, choosing words for precision?"),

    # ===================== Speaking & Listening =====================
    ("sl_discussion", "PROCEDURAL", SL, "Collaborative Discussion", 14, 15,
     ["SL.9-10.1", "SL.9-10.1a", "SL.9-10.1b", "SL.9-10.1c", "SL.9-10.1d"],
     "Participate in collaborative discussions, having read the material, working with peers, propelling the conversation and responding thoughtfully to diverse perspectives.",
     ["Come to a discussion with two prepared questions and one counterexample",
      "Summarise a peer's point before disagreeing with it"],
     "In discussion, does {{name}} build on what others say and respond to the strongest version of their point?"),

    ("sl_sources", "PROCEDURAL", SL, "Integrating and Evaluating Sources Spoken", 15, 16,
     ["SL.9-10.2", "SL.9-10.3"],
     "Integrate multiple sources of information presented in diverse media, and evaluate a speaker's point of view, reasoning, evidence and use of rhetoric.",
     ["Combine a podcast, a chart and an article into one spoken answer",
      "Identify the unstated assumption in a speaker's argument"],
     "Can {{name}} weigh what a speaker says against their evidence and name where the reasoning is weak?"),

    ("sl_present", "PROCEDURAL", SL, "Presenting Findings", 15, 16,
     ["SL.9-10.4", "SL.9-10.5", "SL.9-10.6"],
     "Present information and findings with clear organisation and evidence, use digital media strategically, and adapt speech to task and audience.",
     ["Present a finding with one chart that carries the argument",
      "Cut a presentation from ten minutes to three without losing the claim"],
     "Can {{name}} present findings so the evidence carries the claim, and adapt the same material for a different audience?"),

    ("sl_discussion_adv", "PROCEDURAL", SL, "Advanced Collaborative Discussion", 16, 17,
     ["SL.11-12.1", "SL.11-12.1a", "SL.11-12.1b", "SL.11-12.1c", "SL.11-12.1d"],
     "Initiate and participate in civil discussion, propelling the exchange with prepared evidence and probing questions, and qualifying their own view in response to what they hear.",
     ["Ask a question that exposes the weak link in a peer's case",
      "Change your position publicly and say what evidence moved you"],
     "Does {{name}} move a discussion forward with evidence and questions, and revise their view when the argument warrants it?"),

    ("sl_sources_adv", "PROCEDURAL", SL, "Evaluating Perspectives and Reasoning", 17, 18,
     ["SL.11-12.2", "SL.11-12.3"],
     "Integrate multiple sources of information, evaluating the credibility and accuracy of each, and evaluate a speaker's perspective, reasoning, evidence and rhetorical choices.",
     ["Rank three sources by credibility and justify the ranking",
      "Explain how a speaker's framing makes a weak statistic persuasive"],
     "Can {{name}} judge which source to trust and show how a speaker's rhetoric does persuasive work?"),

    ("sl_present_adv", "PROCEDURAL", SL, "Advanced Presentation and Media", 17, 18,
     ["SL.11-12.4", "SL.11-12.5", "SL.11-12.6"],
     "Present findings with a clear line of reasoning and well-chosen evidence, make strategic use of digital media, and adapt delivery to audience and purpose.",
     ["Design a slide that carries the claim without a script",
      "Adapt a technical talk for a general audience"],
     "Can {{name}} build a presentation whose media and delivery serve the argument rather than decorate it?"),

    # ===================== English Thinking · Reading in content areas =====================
    ("rh_evidence", "PROCEDURAL", ET, "Reading Primary Sources for Evidence", 14, 15,
     ["RH.9-10.1", "RH.9-10.2", "RH.9-10.3"],
     "Cite specific evidence from primary and secondary sources, determine their central ideas, and analyse in detail how a series of events or ideas develops.",
     ["Use a letter's own words to establish what the writer believed",
      "Trace how one decision produces the next three events"],
     "When {{name}} reads a historical source, do they cite its own words and follow how events connect?"),

    ("rh_craft", "CONCEPTUAL", ET, "Craft and Point of View in History Texts", 15, 16,
     ["RH.9-10.4", "RH.9-10.5", "RH.9-10.6"],
     "Determine the meaning of vocabulary in a history text, analyse how its structure advances an explanation, and compare the points of view of two authors writing about the same event.",
     ["Compare two accounts of the same battle and explain the difference in emphasis",
      "Show how a textbook's chronology hides an interpretive choice"],
     "Can {{name}} explain how two authors' positions change the history they tell?"),

    ("rh_integrate", "PROCEDURAL", ET, "Integrating Evidence Across History Sources", 15, 16,
     ["RH.9-10.7", "RH.9-10.8", "RH.9-10.9", "RH.9-10.10"],
     "Integrate quantitative and visual data with text, assess the reasoning and evidence of primary and secondary sources, compare treatments of the same topic, and read history at the grade band.",
     ["Put a census table beside a memoir and see what each shows",
      "Assess whether a primary source could know what it claims"],
     "Can {{name}} combine a chart with a written source, and judge which source could actually know what it asserts?"),

    ("rh_adv_core", "CONCEPTUAL", ET, "Advanced Source Analysis in History", 16, 17,
     ["RH.11-12.1", "RH.11-12.2", "RH.11-12.3", "RH.11-12.4", "RH.11-12.5"],
     "Cite strong evidence from complex historical sources, analyse their central ideas and development, and explain how vocabulary and structure carry an interpretation.",
     ["Show how a treaty's wording makes one reading possible and another not",
      "Explain how a historian's chapter order argues a thesis"],
     "Does {{name}} read a complex historical source for how its language and structure make its argument?"),

    ("rh_adv_integrate", "PROCEDURAL", ET, "Advanced Integration of Historical Sources", 17, 18,
     ["RH.11-12.6", "RH.11-12.7", "RH.11-12.8", "RH.11-12.9", "RH.11-12.10"],
     "Evaluate authors' differing points of view, integrate information from diverse formats, assess reasoning and evidence, and compare treatments of the same topic across primary and secondary sources.",
     ["Compare a primary account with a later history and explain the gap",
      "Judge whether a source's evidence could support its generalisation"],
     "Can {{name}} put a primary account against a later history and explain what each can and cannot establish?"),

    ("rst_read", "PROCEDURAL", ET, "Reading Scientific and Technical Text", 14, 15,
     ["RST.9-10.1", "RST.9-10.2", "RST.9-10.3"],
     "Cite specific evidence from scientific and technical text, determine its central ideas, and follow a multistep procedure precisely when carrying out experiments or technical tasks.",
     ["Use a paper's own data statement as evidence for its conclusion",
      "Follow a protocol exactly and note where it would fail if reordered"],
     "Can {{name}} follow a technical procedure exactly and cite a text's evidence for its conclusion?"),

    ("rst_craft", "CONCEPTUAL", ET, "Craft and Purpose in Science Writing", 15, 16,
     ["RST.9-10.4", "RST.9-10.5", "RST.9-10.6"],
     "Determine the meaning of symbols, terms and phrases in scientific text, analyse how its structure serves its explanation, and analyse an author's purpose in describing a procedure or idea.",
     ["Read a symbol-heavy passage and say what each symbol stands for",
      "Explain why a method section is ordered this way"],
     "Can {{name}} read scientific notation and terminology, and explain why the text is organised as it is?"),

    ("rst_integrate", "PROCEDURAL", ET, "Integrating Data and Technical Information", 15, 16,
     ["RST.9-10.7", "RST.9-10.8", "RST.9-10.9", "RST.9-10.10"],
     "Translate quantitative or technical information between words and visual forms, assess whether reasoning and evidence support a claim, compare findings from several sources, and read science text at the grade band.",
     ["Turn a results table into a sentence and back again without changing the finding",
      "Judge whether the sample can support the paper's claim"],
     "Can {{name}} move between a table and its sentence, and judge whether the evidence could carry the claim?"),

    ("rst_adv", "CONCEPTUAL", ET, "Advanced Science and Technical Reading", 16, 17,
     ["RST.11-12.1", "RST.11-12.2", "RST.11-12.3", "RST.11-12.4", "RST.11-12.5"],
     "Cite strong evidence from complex scientific text, analyse how a text's structure and terminology develop its explanation, and follow a complex multistep procedure with decision points.",
     ["Follow a protocol with conditional branches and say what each branch is for",
      "Show how a paper's terminology commits it to one model"],
     "Can {{name}} follow a complex procedure and explain how a paper's terms and structure commit it to a model?"),

    ("rst_adv_integrate", "PROCEDURAL", ET, "Advanced Integration and Evaluation in Science", 17, 18,
     ["RST.11-12.6", "RST.11-12.7", "RST.11-12.8", "RST.11-12.9", "RST.11-12.10"],
     "Analyse an author's purpose in complex technical text, integrate information from diverse formats, evaluate the reasoning and evidence, and compare findings from several sources.",
     ["Compare two studies' findings and explain the difference by method",
      "Evaluate whether a conclusion overreaches its data"],
     "Can {{name}} compare two studies and explain their disagreement through method rather than opinion?"),

    # ===================== English Thinking · Writing in content areas (WHST) =====================
    ("whst_arg", "CONCEPTUAL", ET, "Argument Writing in History and Science", 14, 15,
     ["WHST.9-10.1", "WHST.9-10.1a", "WHST.9-10.1b", "WHST.9-10.1c", "WHST.9-10.1d", "WHST.9-10.1e"],
     "Write discipline-appropriate arguments about content-area topics, with precise claims, fair treatment of counterclaims, relevant evidence and a conclusion that follows.",
     ["Argue a historical interpretation using two primary sources",
      "State the counterclaim a scientist would raise and answer it with data"],
     "Can {{name}} argue a content-area question with discipline-appropriate evidence and a fair counterclaim?"),

    ("whst_explain", "CONCEPTUAL", ET, "Explanatory Writing in Content Areas", 15, 16,
     ["WHST.9-10.2", "WHST.9-10.2a", "WHST.9-10.2b", "WHST.9-10.2c", "WHST.9-10.2d", "WHST.9-10.2e", "WHST.9-10.2f"],
     "Write explanations of content-area processes and concepts that introduce the topic, organise the material, use precise technical language, and conclude from the explanation.",
     ["Explain a process so a reader could repeat it",
      "Define the terms a reader needs before using them"],
     "Can {{name}} explain a process or concept so precisely that a reader could follow or repeat it?"),

    ("whst_narrative", "REPRESENTATIONAL", ET, "Narrative Accounts in Content Areas", 15, 16,
     ["WHST.9-10.3"],
     "Write a narrative account of a historical event or scientific development that is accurate, well paced and clear about what is known and what is reconstructed.",
     ["Narrate a discovery without inventing dialogue the record lacks",
      "Mark clearly where the account is inference"],
     "Can {{name}} tell a historical or scientific story without inventing what the record does not contain?"),

    ("whst_research", "PROCEDURAL", ET, "Research and Production in Content Areas", 16, 17,
     ["WHST.9-10.4", "WHST.9-10.5", "WHST.9-10.6", "WHST.9-10.7", "WHST.9-10.8", "WHST.9-10.9", "WHST.9-10.10"],
     "Produce and revise content-area writing for task and audience, use technology to publish and link sources, conduct short research, and draw evidence from informational texts.",
     ["Turn a research note into a cited paragraph",
      "Revise a report so its claim appears in the first three sentences"],
     "Can {{name}} carry research notes into a cited, well-organised content-area text?"),

    ("whst_arg_adv", "CONCEPTUAL", ET, "Advanced Argument in History and Science", 16, 17,
     ["WHST.11-12.1", "WHST.11-12.1a", "WHST.11-12.1b", "WHST.11-12.1c", "WHST.11-12.1d", "WHST.11-12.1e"],
     "Write arguments focused on discipline-specific content with precise claims, a structure that establishes relationships, and evidence and reasoning that meet the discipline's standards.",
     ["Argue a causal claim in history and address a rival explanation",
      "Argue a scientific interpretation and specify what would falsify it"],
     "Does {{name}}'s content-area argument meet the discipline's standard for evidence and address the rival explanation?"),

    ("whst_explain_adv", "CONCEPTUAL", ET, "Advanced Explanation in Content Areas", 16, 17,
     ["WHST.11-12.2", "WHST.11-12.2a", "WHST.11-12.2b", "WHST.11-12.2c", "WHST.11-12.2d", "WHST.11-12.2e"],
     "Write explanations of complex content-area ideas that build the topic in stages, use technical language precisely, and conclude from the evidence presented.",
     ["Explain a mechanism so each step is necessary for the next",
      "Conclude from the data rather than restating the aim"],
     "Can {{name}} explain a complex mechanism stage by stage and conclude from evidence rather than intent?"),

    ("whst_research_adv", "PROCEDURAL", ET, "Sustained Research in Content Areas", 17, 18,
     ["WHST.11-12.3", "WHST.11-12.4", "WHST.11-12.5", "WHST.11-12.6", "WHST.11-12.7", "WHST.11-12.8", "WHST.11-12.9", "WHST.11-12.10"],
     "Conduct sustained content-area research, synthesise and cite multiple sources, produce and revise writing for a range of purposes, and narrate developments accurately when asked.",
     ["Synthesise three sources into a short literature summary",
      "Revise a report after new evidence appears"],
     "Can {{name}} sustain a research task, synthesise sources and revise the report as evidence changes?"),
]

# ---------------------------------------------------------------- 先修边
# (topic, prerequisite, strength, reason)
EDGES = [
    # --- 接缝：每个根话题挂回 base（11-14 岁的上游主题） ---
    ("lit_evidence", "mt_dmFnJzxKwz", "hard", "Quoting evidence extends the same move base already asks for at 11-14"),
    ("lit_theme", "mt_wGxq92Na5g", "hard", "Theme tracing at 11-14 is the single-text version of theme development"),
    ("lit_character", "mt_Hqz5y_tWz2", "hard", "Character development in base stops at plot function; complex motive builds on it"),
    ("lit_language", "mt_DVSHx3YMkN", "hard", "Naming devices precedes explaining connotation and cumulative effect"),
    ("lit_structure", "mt_II6iw4BmJI", "hard", "Analysing text structure is the base skill this topic extends to whole works"),
    ("lit_pov", "mt_x2sWtfTeYT", "hard", "Narrative perspective is already met through unreliable narrators"),
    ("info_evidence", "mt_dmFnJzxKwz", "hard", "The same evidence discipline, applied to informational rather than literary text"),
    ("info_central", "mt_9k1qcpvVi_", "soft", "Wide reading supplies the range of nonfiction that central-idea work needs"),
    ("info_unfold", "mt_gMSFymQlrW", "hard", "Evaluating an argument requires first seeing how the argument is unfolded"),
    ("g_grammar", "mt_IdFxLz-UW9", "hard", "Phrases and clauses are the raw material of parallel structure and subordination"),
    ("g_punct", "mt_lsO9O-_eZH", "hard", "Punctuation for clarity at 11-14 is extended to semicolons and colons"),
    ("v_context", "mt_WZnwITSWr8", "hard", "Vocabulary strategies are the procedure this topic makes independent"),
    ("sl_discussion", "mt_Yrjn8jAt1c", "hard", "Formal debate already requires evidence-based turn taking"),
    ("w_arg_claim", "mt_Qxyikkkzam", "hard", "Persuasive writing at 11-14 supplies the claim-and-reason habit"),
    ("w_explain", "mt_zCUIJLdK_s", "hard", "Developed explanatory writing is the base form of the informational essay"),
    ("w_narrative", "mt_BLzNxSSdWu", "hard", "Writing character and dialogue is where narrative craft starts"),
    ("rh_evidence", "mt_dmFnJzxKwz", "soft", "The same evidence discipline applied to sources rather than to literature"),
    ("rst_read", "mt_dmFnJzxKwz", "soft", "Citing evidence carries over from literary to technical reading"),
    ("whst_arg", "mt_gMSFymQlrW", "soft", "Argument evaluation supplies the model for arguing in a discipline"),

    # --- 层内：阅读 · 文学 ---
    ("lit_theme", "lit_evidence", "hard", "A theme claim is only as good as the evidence behind it"),
    ("lit_character", "lit_evidence", "hard", "Motive has to be inferred from quoted evidence"),
    ("lit_language", "lit_character", "soft", "Word choice is first noticed through how it colours a character"),
    ("lit_structure", "lit_evidence", "hard", "Structural claims also need textual evidence"),
    ("lit_pov", "lit_character", "soft", "A narrator's position is read through what they reveal about others"),
    ("lit_medium", "lit_structure", "soft", "Adaptation is studied by comparing structures across media"),
    ("lit_source", "lit_language", "soft", "Allusions work through the connotations of the borrowed material"),
    ("lit_band", "lit_pov", "soft", "Sustained reading is where perspective and structure are practised at length"),
    ("lit_evidence_adv", "lit_evidence", "hard", "Handling ambiguity is an extension of citing evidence"),
    ("lit_theme_adv", "lit_theme", "hard", "Two interacting themes presuppose single-theme tracking"),
    ("lit_choices_adv", "lit_character", "hard", "Authorial choice is read through character and plot development"),
    ("lit_words_adv", "lit_language", "hard", "Multiple meanings are an extension of connotation work"),
    ("lit_structure_adv", "lit_structure", "hard", "Whole-work structure extends scene-level structural analysis"),
    ("lit_irony_adv", "lit_words_adv", "soft", "Irony is a gap between stated and intended meaning, i.e. a meaning problem"),
    ("lit_readings_adv", "lit_medium", "hard", "Comparing adaptations is the base case of comparing interpretations"),
    ("lit_tradition_adv", "lit_theme_adv", "soft", "Traditions are recognised by shared themes treated differently"),
    ("lit_band_adv", "lit_evidence_adv", "soft", "Reading at band requires the evidence discipline in place"),

    # --- 层内：阅读 · 信息类 ---
    ("info_central", "info_evidence", "hard", "A central idea is established from cited evidence"),
    ("info_unfold", "info_central", "hard", "Seeing how an idea develops presupposes identifying it"),
    ("info_words", "info_evidence", "soft", "Tone claims rest on quoted words"),
    ("info_structure", "info_unfold", "hard", "Structure explains the order in which the idea unfolds"),
    ("info_rhetoric", "info_structure", "soft", "Purpose is read off the choices the structure makes visible"),
    ("info_medium", "info_evidence", "soft", "Comparing accounts requires evidence from each"),
    ("info_argument", "info_rhetoric", "hard", "Judging reasoning requires knowing what the text is trying to do"),
    ("info_docs", "info_argument", "soft", "Founding documents are argued with, so argument evaluation comes first"),
    ("info_band", "info_unfold", "soft", "Sustained nonfiction reading practises idea development at length"),
    ("info_evidence_adv", "info_evidence", "hard", "Evidence work at 11-12 extends the 9-10 discipline"),
    ("info_central_adv", "info_central", "hard", "Two central ideas presuppose finding one"),
    ("info_unfold_adv", "info_unfold", "hard", "Idea interaction extends idea development"),
    ("info_words_adv", "info_words", "hard", "Tone and meaning work at 11-12 extends the 9-10 version"),
    ("info_structure_adv", "info_structure", "hard", "Judging effectiveness extends describing structure"),
    ("info_rhetoric_adv", "info_rhetoric", "hard", "Rhetorical analysis at 11-12 extends purpose analysis"),
    ("info_sources_adv", "info_medium", "hard", "Integrating sources begins with comparing accounts"),
    ("info_premises_adv", "info_argument", "hard", "Premises are what the earlier argument evaluation stops short of"),
    ("info_docs_adv", "info_docs", "hard", "Earlier documents are read again with premises and rhetoric in view"),
    ("info_band_adv", "info_central_adv", "soft", "Band-level reading practises the advanced central-idea work"),

    # --- 层内：写作 ---
    ("w_arg_evidence", "w_arg_claim", "hard", "Evidence is developed for a claim that already exists"),
    ("w_arg_style", "w_arg_evidence", "hard", "Stance and conclusion are settled once the evidence is arranged"),
    ("w_explain_finish", "w_explain", "hard", "Precision and conclusion presuppose a developed explanation"),
    ("w_production", "w_arg_evidence", "hard", "Revision works on writing that has a claim and evidence"),
    ("w_production", "w_explain_finish", "soft", "The same production cycle serves informational writing"),
    ("w_research", "w_production", "hard", "Research is carried out through the writing process already learned"),
    ("w_evidence_draw", "w_research", "soft", "Drawing evidence is what a research question finally demands"),
    ("w_evidence_draw", "lit_evidence", "soft", "The evidence comes from the literary reading skill"),
    ("w_arg_adv", "w_arg_style", "hard", "Advanced argument extends stance and conclusion work"),
    ("w_explain_adv", "w_explain_finish", "hard", "Advanced explanation extends the precision-and-finish stage"),
    ("w_narrative_adv", "w_narrative", "hard", "Narrative craft is developed further at 11-12"),
    ("w_production_adv", "w_production", "hard", "The production cycle is repeated with sharper judgement"),
    ("w_research_adv", "w_research", "hard", "Extended research extends the short research project"),
    ("w_research_adv", "info_sources_adv", "soft", "Synthesis depends on integrating multiple sources"),
    ("w_range_adv", "w_production_adv", "soft", "Range is demonstrated through a working production process"),

    # --- 层内：语法与词汇 ---
    ("g_style", "g_grammar", "soft", "Style choices are made from grammatical options"),
    ("g_grammar_adv", "g_grammar", "hard", "Usage questions extend grammatical control"),
    ("g_punct_adv", "g_punct", "hard", "Hyphenation and spelling extend punctuation conventions"),
    ("g_style_adv", "g_style", "hard", "Syntax for effect extends style-for-purpose work"),
    ("v_figurative", "v_context", "hard", "Figures of speech are read through word meaning in context"),
    ("v_academic", "v_context", "soft", "Academic words are learned by the same infer-and-verify route"),
    ("v_context_adv", "v_context", "hard", "Multiple senses extend the meaning-in-context procedure"),
    ("v_figurative_adv", "v_figurative", "hard", "Figurative analysis at 11-12 extends the 9-10 version"),
    ("v_academic_adv", "v_academic", "hard", "Independent vocabulary gathering extends taught academic vocabulary"),

    # --- 层内：听说 ---
    ("sl_sources", "sl_discussion", "hard", "Evaluating sources presupposes discussing them"),
    ("sl_present", "sl_sources", "soft", "Presentation organises the material already evaluated"),
    ("sl_discussion_adv", "sl_discussion", "hard", "Advanced discussion extends the collaborative form"),
    ("sl_sources_adv", "sl_sources", "hard", "Credibility judgement extends source evaluation"),
    ("sl_present_adv", "sl_present", "hard", "Advanced presentation extends presenting findings"),

    # --- 层内：跨科读写 ---
    ("rh_craft", "rh_evidence", "hard", "Craft and point of view are read from sources already cited"),
    ("rh_integrate", "rh_craft", "soft", "Integration follows from reading each source's craft"),
    ("rh_adv_core", "rh_evidence", "hard", "Advanced source analysis extends citation work"),
    ("rh_adv_integrate", "rh_adv_core", "hard", "Integration extends single-source analysis"),
    ("rst_craft", "rst_read", "hard", "Purpose and structure are analysed on text already read"),
    ("rst_integrate", "rst_craft", "soft", "Data integration follows from reading purpose and structure"),
    ("rst_adv", "rst_read", "hard", "Complex procedure work extends following a procedure"),
    ("rst_adv_integrate", "rst_adv", "hard", "Evaluation extends analysis of complex text"),
    ("whst_explain", "whst_arg", "hard", "Explanation is written after arguing in the same discipline"),
    ("whst_narrative", "whst_arg", "soft", "Narrative accounts share the evidence discipline of content-area argument"),
    ("whst_research", "whst_explain", "hard", "Research writing extends explanatory writing in the discipline"),
    ("whst_arg_adv", "whst_arg", "hard", "Advanced content-area argument extends the 9-10 form"),
    ("whst_explain_adv", "whst_explain", "hard", "Advanced explanation extends the 9-10 explanation"),
    ("whst_research_adv", "whst_research", "hard", "Sustained research extends the short content-area project"),
    ("whst_arg", "w_arg_claim", "soft", "Content-area argument reuses the claim-and-reason form"),
    ("rh_evidence", "info_evidence", "soft", "Source reading reuses the evidence discipline of informational text"),

    # --- 第一轮叶子分诊：跨支真漏连（阅读→写作、词汇→文学、语法→修改、整合→研究） ---
    ("w_evidence_draw", "lit_evidence_adv", "soft",
     "Written analysis can only quote as well as the literary evidence itself was read"),
    ("w_evidence_draw", "info_central_adv", "soft",
     "Drawing evidence from nonfiction requires having found the central idea first"),
    ("whst_research", "rh_integrate", "soft",
     "Content-area research writing starts from sources already integrated in history reading"),
    ("whst_research", "rst_integrate", "soft",
     "The same research task needs data and technical information already integrated"),
    ("whst_research_adv", "rh_adv_integrate", "soft",
     "Sustained research assumes sources have been compared and judged"),
    ("whst_research_adv", "rst_adv_integrate", "soft",
     "Sustained research assumes technical findings have been compared"),
    ("lit_words_adv", "v_context_adv", "soft",
     "Reading multiple meanings presupposes settling which sense a word carries"),
    ("w_production_adv", "g_style_adv", "soft",
     "Syntax-for-effect is a revision move the production cycle draws on"),
    ("sl_present_adv", "w_research_adv", "soft",
     "Presenting findings depends on research that has already been synthesised"),
]

TYPE_DEFAULT = "CONCEPTUAL"

# ccss-ela 池里 Speaking & Listening 的 code 带全前缀（CCSS.ELA-Literacy.SL.9-10.1），
# 其余条带（RL/RI/W/L/RH/RST/WHST）是短码。作者层写短码，这里统一补全。
SL_PREFIX = "CCSS.ELA-Literacy."


def code_of(c):
    if c.startswith("SL."):
        return SL_PREFIX + c
    return c


def build():
    ids = [t[0] for t in TOPICS]
    assert len(ids) == len(set(ids)), "duplicate topic id"

    def full(i):
        return i if i.startswith("mt_") else "mtx_en_" + i

    indeg = {full(t[0]): 0 for t in TOPICS}
    for t, p, s, r in EDGES:
        if not p.startswith("mt_") or p.startswith("mtx_"):
            indeg[full(t)] += 1
    n = len(TOPICS)

    topics = []
    for (tid, typ, dom, name, a0, a1, codes, desc, ev, prompt) in TOPICS:
        topics.append({
            "id": full(tid),
            "type": typ if typ else TYPE_DEFAULT,
            "subject": "English",
            "domain": dom,
            "name": name,
            "description": desc,
            "centrality": round(indeg[full(tid)] / (n - 1), 4),
            "evidence": ev,
            "assessmentPrompt": prompt,
            "standards": [c if ":" in c else "ccss-ela:" + code_of(c) for c in codes],
            "ageRangeStart": a0,
            "ageRangeEnd": a1,
        })

    deps = []
    for t, p, s, r in EDGES:
        deps.append({
            "topicId": full(t),
            "prerequisiteId": full(p),
            "strength": s,
            "reason": r,
        })

    os.makedirs(OUT, exist_ok=True)
    tp = {
        "version": "hs-v1",
        "note": "Marble Skill Taxonomy 的高中扩展层（English，Grade 9-12）。字段与 os-taxonomy v1 的 topics.json 同构；"
                "id 用 mtx_en_ 前缀；domain 复用上游英语 6 个既有域；每条主题至少认领 1 个 ccss-ela 9-12 码。"
                "生成脚本 scripts/author_marble_hs_english.py，校验 scripts/validate_marble_hs.py。",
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
        "note": "English 扩展层先修边。指向 mt_ 的边是接缝（挂回 Marble 原库），指向 mtx_en_ 的边是层内边。",
        "baseSha256": BASE_SHA,
        "edgeCount": len(deps),
        "dependencies": deps,
    }
    with open(os.path.join(OUT, "topics_hs_english.json"), "w", encoding="utf-8") as f:
        json.dump(tp, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(os.path.join(OUT, "dependencies_hs_english.json"), "w", encoding="utf-8") as f:
        json.dump(dp, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("topics %d -> data/marble_hs/topics_hs_english.json" % len(topics))
    print("edges  %d -> data/marble_hs/dependencies_hs_english.json" % len(deps))
    print("codes  %d unique" % len({c for t in TOPICS for c in t[6]}))


if __name__ == "__main__":
    build()
