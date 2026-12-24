# -*- coding: utf-8 -*-
"""Marble 高中扩展层 · Biology（Grade 9-12）账本。

锚点用 AP Biology 的单元编号（U1-U8），池在 data/marble_hs/standards_precollege_science.json
（scripts/author_precollege_science.py）。Marble 上游没有高中生物锚点（D-347 已实测）。

domain 全部复用上游既有域：U1 生物化学进 Matter & Materials，细胞/遗传/演化进
Organisms & Life Processes，稳态进 The Human Body，生态进 Ecosystems & Habitats。
生物不需要像物理、化学那样新增域——上游的「生命世界」与「生态与栖息地」本来就够放。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "marble_hs")
BASE_SHA = "f81676d305ecdaaff44e958747dc454c225debd431ecfd6a56c88ba0e12cf63e"
PREFIX = "mtx_bio_"

MM = "Matter & Materials"
OL = "Organisms & Life Processes"
HB = "The Human Body"
EC = "Ecosystems & Habitats"

TOPICS = [
    # ---------------- U1 生命的化学 ----------------
    ("water", "CONCEPTUAL", MM, "Water, Hydrogen Bonding and Life", 14, 15, ["U1/water-hbonding"],
     "Explain how hydrogen bonding gives water its cohesion, high specific heat and solvent power, and why those properties make life in water possible.",
     ["Explain why water moderates temperature",
      "Explain why ice floats and why that matters in a pond"],
     "Can {{name}} connect hydrogen bonding to a property that matters for living things?"),
    ("elements", "CONCEPTUAL", MM, "Elements of Life and Macromolecule Composition", 14, 15, ["U1/elements-life"],
     "Name the elements life is built from, and explain why carbon can form the diversity of stable skeletons that biomolecules need.",
     ["List the elements present in all four macromolecule classes",
      "Explain carbon's four-bond versatility"],
     "Can {{name}} say what life is made of and why carbon is central?"),
    ("polymers", "PROCEDURAL", MM, "Dehydration Synthesis and Hydrolysis", 15, 16, ["U1/macromolecules"],
     "Write the condensation and hydrolysis reactions that build and break polymers, and say which macromolecule class each monomer belongs to.",
     ["Write the reaction joining two glucose units",
      "Explain why digestion is hydrolysis"],
     "Can {{name}} write the build-and-break reaction and name the monomer?"),
    ("carbslipids", "CONCEPTUAL", MM, "Carbohydrates and Lipids: Structure to Function", 15, 16, ["U1/carbohydrates-lipids"],
     "Relate the structure of sugars, starch, cellulose and of saturated versus unsaturated fats to the energy storage and membrane roles they serve.",
     ["Explain why cellulose is indigestible to humans but starch is not",
      "Explain why unsaturated fats are liquid at room temperature"],
     "Can {{name}} predict a biological role from a macromolecule's structure?"),
    ("proteins", "CONCEPTUAL", MM, "Protein Structure and Folding", 15, 16, ["U1/proteins"],
     "Describe the four levels of protein structure and explain how primary sequence and environment determine the folded shape and its function.",
     ["Explain what happens to a protein when it is heated",
      "Predict the effect of one substituted amino acid on folding"],
     "Can {{name}} trace function back to sequence and shape?"),
    ("nucleic", "CONCEPTUAL", MM, "Nucleic Acid Structure and Directionality", 15, 16, ["U1/nucleic-acids"],
     "Describe nucleotide structure, the 5' to 3' directionality of a strand, and how antiparallel pairing carries information.",
     ["Label the 5' and 3' ends of a drawn strand",
      "Explain why the two strands are antiparallel"],
     "Can {{name}} read directionality off a strand and explain why it matters?"),

    # ---------------- U2 细胞结构与功能 ----------------
    ("organelles", "CONCEPTUAL", OL, "Organelles and Cellular Structures", 15, 16, ["U2/cellular-structure"],
     "Match each organelle to its function and explain why cells need internal membranes rather than one open compartment.",
     ["Match ribosome, mitochondrion and Golgi to their jobs",
      "Explain what a cell would lose without a nucleus"],
     "Can {{name}} assign a function to an organelle and justify it?"),
    ("surfacearea", "PROCEDURAL", OL, "Cell Size and Surface-Area-to-Volume Ratio", 15, 16, ["U2/cell-size"],
     "Compute surface-area-to-volume ratios, and use them to explain why cells stay small and why exchange surfaces are folded.",
     ["Compare the ratio for two cubes of different size",
      "Explain why a large cell cannot rely on diffusion alone"],
     "Can {{name}} compute the ratio and predict the consequence for exchange?"),
    ("transport", "CONCEPTUAL", OL, "Membranes and Transport Mechanisms", 15, 16, ["U2/membrane-transport"],
     "Distinguish diffusion, facilitated diffusion, active transport and bulk transport by energy use and direction, and predict which a given solute needs.",
     ["Decide how glucose enters a cell against its gradient",
      "Explain the role of a channel protein"],
     "Can {{name}} choose a transport mechanism and justify it with energy and gradient?"),
    ("osmosis", "PROCEDURAL", OL, "Osmosis, Tonicity and Osmoregulation", 15, 16, ["U2/osmoregulation"],
     "Predict water movement between solutions of different tonicity, and explain how cells and organisms regulate their water balance.",
     ["Predict what happens to a plant cell in pure water",
      "Explain why a kidney must spend energy to concentrate urine"],
     "Can {{name}} predict water movement and name the regulation it requires?"),
    ("compartments", "CONCEPTUAL", OL, "Compartmentalisation and Its Benefits", 15, 16, ["U2/compartmentalization"],
     "Explain how membrane-bound compartments let incompatible reactions coexist and let a cell keep local conditions different from the outside.",
     ["Explain why lysosomes must stay separate from the cytosol",
      "Explain how a proton gradient can be stored across a membrane"],
     "Can {{name}} explain what a compartment buys the cell?"),

    # ---------------- U3 细胞能量 ----------------
    ("enzymes", "PROCEDURAL", OL, "Enzymes, Kinetics and Regulation", 16, 17, ["U3/enzymes"],
     "Explain enzyme action with the induced-fit model, read rate against substrate concentration, and predict the effects of temperature, pH and inhibitors.",
     ["Predict how a competitive inhibitor changes a rate curve",
      "Explain why an enzyme has an optimum pH"],
     "Can {{name}} predict a rate change and name the mechanism behind it?"),
    ("atp", "CONCEPTUAL", OL, "Cellular Energy and ATP Coupling", 16, 17, ["U3/cellular-energy"],
     "Explain ATP as a reusable energy currency and how exergonic and endergonic reactions are coupled through it.",
     ["Explain why ATP hydrolysis can drive an endergonic step",
      "Explain why ATP is not a long-term energy store"],
     "Can {{name}} explain coupling with ATP in a specific pathway?"),
    ("photosynthesis", "PROCEDURAL", OL, "Photosynthesis: Light Reactions and Calvin Cycle", 16, 17, ["U3/photosynthesis"],
     "Trace energy and electrons from light absorption through the light reactions to the Calvin cycle, and say where ATP and NADPH are made and spent.",
     ["Name where oxygen comes from in photosynthesis",
      "Explain what happens to the Calvin cycle in the dark"],
     "Can {{name}} follow the energy from photon to sugar?"),
    ("respiration", "PROCEDURAL", OL, "Cellular Respiration and Fermentation", 16, 17, ["U3/respiration"],
     "Trace carbon and electrons through glycolysis, the Krebs cycle and oxidative phosphorylation, and explain when a cell switches to fermentation.",
     ["Count the ATP yield per glucose in aerobic respiration",
      "Explain why a sprinter's muscles produce lactate"],
     "Can {{name}} account for the energy and the carbon through respiration?"),

    # ---------------- U4 细胞通讯与细胞周期 ----------------
    ("signalling", "CONCEPTUAL", OL, "Local and Long-Distance Cell Signalling", 16, 17, ["U4/cell-communication"],
     "Compare paracrine, synaptic and endocrine signalling by distance and speed, and describe the three stages of a signal pathway.",
     ["Classify a hormone and a neurotransmitter by signalling type",
      "Name the reception, transduction and response stages in one example"],
     "Can {{name}} classify a signal by range and trace its three stages?"),
    ("transduction", "CONCEPTUAL", OL, "Signal Transduction and Second Messengers", 16, 17, ["U4/signal-transduction"],
     "Explain how a receptor activates a cascade, why amplification matters, and how second messengers carry a signal inside the cell.",
     ["Explain how one hormone molecule can change many enzymes",
      "Explain what a kinase cascade does to a signal"],
     "Can {{name}} explain amplification and the role of a second messenger?"),
    ("feedback", "CONCEPTUAL", HB, "Feedback and Homeostatic Regulation", 16, 17, ["U4/feedback"],
     "Distinguish negative from positive feedback, and explain how a set point is defended by sensors, controllers and effectors.",
     ["Trace negative feedback in body temperature control",
      "Explain why positive feedback must end"],
     "Can {{name}} draw a feedback loop and say which kind it is?"),
    ("cellcycle", "CONCEPTUAL", OL, "Cell Cycle Phases and Checkpoints", 16, 17, ["U4/cell-cycle"],
     "Order the phases of the cell cycle, explain what each checkpoint tests, and describe what happens when checkpoint control fails.",
     ["Order G1, S, G2 and M and say what each does",
      "Explain how a lost checkpoint can lead to cancer"],
     "Can {{name}} place a checkpoint and explain the cost of losing it?"),

    # ---------------- U5 遗传 ----------------
    ("meiosis", "PROCEDURAL", OL, "Meiosis and the Sources of Genetic Diversity", 16, 17, ["U5/meiosis"],
     "Follow chromosomes through meiosis I and II, and explain how crossing over and independent assortment create new combinations.",
     ["Draw chromosome behaviour in meiosis I",
      "Explain why siblings differ genetically"],
     "Can {{name}} explain where the variation in gametes comes from?"),
    ("mendelian", "PROCEDURAL", OL, "Mendelian Genetics and Probability", 16, 17, ["U5/mendelian"],
     "Set up Punnett squares and probability rules for monohybrid and dihybrid crosses, and predict offspring ratios for given parents.",
     ["Predict the ratio from a dihybrid cross",
      "Compute the chance that two carriers have an affected child"],
     "Can {{name}} set up a cross and compute the expected ratio?"),
    ("nonmendelian", "CONCEPTUAL", OL, "Non-Mendelian Inheritance Patterns", 16, 17, ["U5/non-mendelian"],
     "Recognise incomplete dominance, codominance, multiple alleles, sex linkage and polygenic traits, and explain why ratios deviate from Mendel's.",
     ["Explain why a snapdragon cross gives pink heterozygotes",
      "Explain why a sex-linked trait appears mostly in males"],
     "Can {{name}} name the pattern and explain the ratio it produces?"),
    ("environment", "CONCEPTUAL", OL, "Environment and Phenotype", 16, 17, ["U5/environment-phenotype"],
     "Explain phenotype as the product of genotype and environment, and describe cases where the environment changes expression without changing the genes.",
     ["Explain how identical twins can differ",
      "Give a trait whose expression depends on temperature or diet"],
     "Can {{name}} separate what the genes set from what the environment supplies?"),
    ("chisquare", "PROCEDURAL", OL, "Chi-Square Analysis of Genetic Data", 16, 17, ["U5/chi-square"],
     "Compute a chi-square statistic for observed against expected counts, use degrees of freedom, and state what the result does and does not prove.",
     ["Compute chi-square for a 3:1 expectation",
      "Explain what failing to reject the null hypothesis means here"],
     "Can {{name}} run the test and read the conclusion honestly?"),

    # ---------------- U6 基因表达与生物技术 ----------------
    ("dnarna", "CONCEPTUAL", OL, "DNA and RNA Structure", 17, 18, ["U6/dna-rna"],
     "Compare DNA with RNA in sugar, bases, strands and stability, and explain how base pairing supports both storage and copying.",
     ["Explain why RNA can fold into shapes DNA cannot",
      "Explain how complementary pairing enables copying"],
     "Can {{name}} compare the two molecules and say what each is for?"),
    ("replication", "PROCEDURAL", OL, "DNA Replication and Its Enzymes", 17, 18, ["U6/replication"],
     "Describe semiconservative replication, assign helicase, polymerase, primase and ligase to their jobs, and explain why replication is discontinuous on one strand.",
     ["Explain why the lagging strand is made in fragments",
      "Say what would fail without ligase"],
     "Can {{name}} run the replication fork and name each enzyme's job?"),
    ("transcription", "PROCEDURAL", OL, "Transcription and RNA Processing", 17, 18, ["U6/transcription"],
     "Describe initiation, elongation and termination of transcription, and explain capping, polyadenylation and splicing in eukaryotes.",
     ["Explain why a pre-mRNA must be spliced",
      "Explain how alternative splicing makes two proteins from one gene"],
     "Can {{name}} explain what transcription produces and how it is processed?"),
    ("translation", "PROCEDURAL", OL, "Translation and the Genetic Code", 17, 18, ["U6/translation"],
     "Read the genetic code as triplets, describe ribosome, tRNA and codon interaction, and predict the effect of a given change in the mRNA.",
     ["Translate a short mRNA into a peptide",
      "Explain why the code is redundant but not ambiguous"],
     "Can {{name}} turn an mRNA into a peptide and explain the code's rules?"),
    ("regulation", "CONCEPTUAL", OL, "Regulation of Gene Expression", 17, 18, ["U6/gene-regulation"],
     "Explain how prokaryotes use operons and eukaryotes use transcription factors, chromatin state and RNA processing to control when genes are expressed.",
     ["Explain how an operon responds to a repressor",
      "Explain why cell types differ though their DNA is the same"],
     "Can {{name}} explain how a cell decides which genes to express?"),
    ("mutations", "CONCEPTUAL", OL, "Mutations and Phenotypic Consequences", 17, 18, ["U6/mutations"],
     "Classify point mutations as silent, missense or nonsense, and predict how a frameshift differs from a substitution in its effect.",
     ["Predict the effect of an insertion of one base",
      "Explain why a silent mutation may still matter"],
     "Can {{name}} predict the consequence of a mutation from its type?"),
    ("biotech", "PROCEDURAL", OL, "PCR, Gel Electrophoresis and Sequencing", 17, 18, ["U6/biotechnology"],
     "Describe what PCR amplifies, what gel electrophoresis separates, and how Sanger sequencing reads a sequence; choose the method for a given question.",
     ["Explain how a gel separates fragments of different length",
      "Say which method you would use to amplify a trace sample"],
     "Can {{name}} choose a technique and explain the principle it uses?"),

    # ---------------- U7 演化 ----------------
    ("evidence", "CONCEPTUAL", OL, "Evidence for Evolution and Artificial Selection", 17, 18, ["U7/selection-evidence"],
     "Evaluate fossil, anatomical, molecular and experimental evidence for common descent, and explain how artificial selection demonstrates selection's power.",
     ["Explain what a vestigial structure evidences",
      "Use a breeding example to show selection changing a population"],
     "Can {{name}} weigh a piece of evidence and say what it supports?"),
    ("hardyweinberg", "PROCEDURAL", OL, "Hardy-Weinberg Equilibrium and Allele Frequencies", 17, 18, ["U7/hardy-weinberg"],
     "Apply Hardy-Weinberg to compute allele and genotype frequencies, and use departure from it as evidence that a population is evolving.",
     ["Compute allele frequencies from genotype counts",
      "Name the conditions a population must meet to stay at equilibrium"],
     "Can {{name}} use Hardy-Weinberg and say what breaking it implies?"),
    ("phylogeny", "PROCEDURAL", OL, "Phylogenetic Trees and Shared Characters", 17, 18, ["U7/phylogeny"],
     "Read a phylogenetic tree for common ancestry and time of divergence, and choose shared derived characters over shared ancestral ones when building one.",
     ["Identify the most recent common ancestor of two taxa",
      "Explain why a shared ancestral trait cannot group a clade"],
     "Can {{name}} read a tree and justify a grouping with derived characters?"),
    ("speciation", "CONCEPTUAL", OL, "Speciation and Reproductive Isolation", 17, 18, ["U7/speciation"],
     "Distinguish allopatric from sympatric speciation, and explain how pre- and post-zygotic barriers keep gene pools apart.",
     ["Explain how a river can split one species into two",
      "Give a post-zygotic barrier and explain its effect"],
     "Can {{name}} name the barrier and explain how a new species separates?"),
    ("ancestry", "CONCEPTUAL", OL, "Common Ancestry and Continuing Evolution", 17, 18, ["U7/common-ancestry"],
     "Explain why shared molecular machinery across all life supports common ancestry, and why evolution is a continuing process rather than a finished history.",
     ["Explain what conserved ribosomal RNA implies",
      "Give evidence that a population is evolving now"],
     "Can {{name}} argue from shared molecules to shared ancestry?"),

    # ---------------- U8 生态 ----------------
    ("energyflow", "PROCEDURAL", EC, "Energy Flow and Trophic Efficiency", 17, 18, ["U8/energy-flow"],
     "Compute energy transfer between trophic levels, explain the roughly ten-percent rule, and predict how a change at one level propagates upward.",
     ["Compute the energy reaching the third trophic level",
      "Explain why food chains are short"],
     "Can {{name}} follow energy through a food chain and quantify the loss?"),
    ("biogeochem", "CONCEPTUAL", EC, "Biogeochemical Cycles", 17, 18, ["U8/biogeochemical"],
     "Trace carbon, nitrogen and water through living and non-living reservoirs, and explain how a human change alters a cycle's balance.",
     ["Trace one carbon atom from the atmosphere to a fossil fuel",
      "Explain why excess nitrogen fertiliser harms a lake"],
     "Can {{name}} trace an element through its cycle and name a disruption?"),
    ("populations", "PROCEDURAL", EC, "Population Growth and Carrying Capacity", 17, 18, ["U8/population-ecology"],
     "Distinguish exponential from logistic growth, identify density-dependent and density-independent limits, and predict a population's trajectory.",
     ["Sketch logistic growth and label the carrying capacity",
      "Classify a drought as density-dependent or independent"],
     "Can {{name}} choose a growth model and justify the limits it assumes?"),
    ("community", "CONCEPTUAL", EC, "Community Interactions and Succession", 17, 18, ["U8/community"],
     "Classify competition, predation, mutualism and parasitism by their effect on each species, and describe primary versus secondary succession.",
     ["Classify a bee-flower relationship and say who benefits",
      "Explain why secondary succession is faster"],
     "Can {{name}} classify an interaction and predict its effect on both species?"),
    ("biodiversity", "CONCEPTUAL", EC, "Biodiversity and Ecosystem Resilience", 17, 18, ["U8/biodiversity"],
     "Explain how species richness and functional diversity buffer an ecosystem against disturbance, and why a keystone species loss can cascade.",
     ["Explain why a diverse community recovers faster",
      "Predict the effect of removing a keystone predator"],
     "Can {{name}} link diversity to resilience and predict a cascade?"),
]

EDGES = [
    # 接缝
    ("elements", "mt_Be1A88GUpu", "soft", "The carbon cycle is where carbon as the element of life is first met"),
    ("water", "mt_i80I-1MLP2", "soft", "How diffusion works begins with water as the medium"),
    ("polymers", "mt_0NlbulkB5P", "soft", "Digestion and enzymes is hydrolysis in the body"),
    ("proteins", "mt_0NlbulkB5P", "soft", "Digestive enzymes are proteins acting on proteins"),
    ("organelles", "mt_roinupb_7L", "soft", "Cancer and stem cells is where cell division is first met"),
    ("transport", "mt_i80I-1MLP2", "hard", "Diffusion is the base case of membrane transport"),
    ("osmosis", "mt_i80I-1MLP2", "soft", "Diffusion across a membrane is osmosis"),
    ("enzymes", "mt_0NlbulkB5P", "hard", "Digestion and enzymes is the base topic itself"),
    ("respiration", "mt_mquPi2IP-J", "hard", "Aerobic respiration is the base topic itself"),
    ("respiration", "mt_TKZefYXaVS", "soft", "Anaerobic respiration is the fermentation case"),
    ("feedback", "mt_J40cOn7VWn", "hard", "How the body stays in balance is the base topic"),
    ("feedback", "mt_zaXr5wcJD2", "soft", "Body temperature regulation is one feedback loop"),
    ("signalling", "mt_okUMpHsV-P", "soft", "Neurons and the brain is synaptic signalling"),
    ("cellcycle", "mt_roinupb_7L", "hard", "Cancer and stem cells is the checkpoint case"),
    ("meiosis", "mt_6aJUzBYGNs", "hard", "Chromosomes, genes and DNA is the base topic"),
    ("mendelian", "mt_o7FJPDsHiW", "hard", "Predicting inherited traits is the base topic"),
    ("nonmendelian", "mt_o7FJPDsHiW", "soft", "Trait prediction is where the simple ratio first fails"),
    ("environment", "mt_k1HXbEwG8f", "soft", "Variation in species is where environment enters"),
    ("dnarna", "mt_6aJUzBYGNs", "hard", "Chromosomes, genes and DNA is the base of the molecule"),
    ("mutations", "mt_rOqo-8GeKt", "hard", "Genetic mutation is the base topic"),
    ("biotech", "mt_rOqo-8GeKt", "soft", "Mutation detection is where the techniques are used"),
    ("evidence", "mt_ohUnzoI_nx", "hard", "Evidence for evolution is the base topic"),
    ("speciation", "mt_FuVEZ1Ac9s", "hard", "How natural selection works is the base mechanism"),
    ("ancestry", "mt_FuVEZ1Ac9s", "soft", "Natural selection is one part of the continuing process"),
    ("phylogeny", "mt_ohUnzoI_nx", "soft", "Evidence for evolution is where trees are read"),
    ("energyflow", "mt_YvCgDM0Scg", "hard", "Toxins in food chains is the base of trophic transfer"),
    ("biogeochem", "mt_Be1A88GUpu", "hard", "The carbon cycle is the base topic"),
    ("populations", "mt_JSUGQ5Repv", "soft", "Species distribution is where population limits are seen"),
    ("biodiversity", "mt_xSs0xAd6i1", "hard", "Biodiversity and resilience is the base topic"),
    ("community", "mt_-r3B4FQyX3", "soft", "Extinction and rapid change is a community-level outcome"),

    # U1
    ("polymers", "elements", "hard", "Polymer building needs the element inventory"),
    ("proteins", "polymers", "hard", "Proteins are polymers built by condensation"),
    ("nucleic", "polymers", "hard", "Nucleic acids are polymers of nucleotides"),
    ("carbslipids", "polymers", "soft", "Carbs and lipids are read as built or stored units"),
    ("water", "elements", "soft", "Water is the medium the elements sit in"),

    # U2
    ("transport", "organelles", "hard", "Transport is a property of the plasma membrane"),
    ("osmosis", "transport", "hard", "Osmosis is transport of water specifically"),
    ("compartments", "organelles", "hard", "Compartments are what organelles are"),
    ("surfacearea", "organelles", "soft", "Organelle structure sets the exchange geometry"),

    # U3
    ("atp", "enzymes", "soft", "ATP coupling is run by enzymes"),
    ("photosynthesis", "atp", "hard", "The light reactions make ATP"),
    ("respiration", "atp", "hard", "Respiration regenerates ATP"),
    ("photosynthesis", "compartments", "soft", "The chloroplast is the compartment that makes it possible"),

    # U4
    ("transduction", "signalling", "hard", "Transduction is the middle stage of the pathway"),
    ("feedback", "signalling", "soft", "Homeostasis is long-distance signalling closing a loop"),
    ("cellcycle", "signalling", "soft", "Checkpoints are signalling decisions"),

    # U5
    ("mendelian", "meiosis", "hard", "Mendel's ratios come from meiotic segregation"),
    ("nonmendelian", "mendelian", "soft", "The exceptions are defined against Mendel's ratios"),
    ("chisquare", "mendelian", "hard", "The test compares data with an expected ratio"),
    ("environment", "nonmendelian", "soft", "Environment is the other source of deviation"),

    # U6
    ("replication", "dnarna", "hard", "Replication needs the double-helix structure"),
    ("transcription", "dnarna", "hard", "Transcription reads one strand of the same structure"),
    ("translation", "transcription", "hard", "Translation needs a transcript to read"),
    ("regulation", "transcription", "hard", "Regulation acts on transcription"),
    ("mutations", "replication", "soft", "Replication errors are where mutations arise"),
    ("biotech", "replication", "soft", "PCR is replication done in a tube"),

    # U7
    ("hardyweinberg", "mendelian", "hard", "Allele frequencies are Mendel's bookkeeping at population scale"),
    ("phylogeny", "evidence", "hard", "Trees are a way of reading the evidence"),
    ("speciation", "hardyweinberg", "soft", "Isolation shows up as diverging frequencies"),
    ("ancestry", "phylogeny", "hard", "Common ancestry is what a tree asserts"),

    # U8
    ("biogeochem", "energyflow", "soft", "Both are matter and energy accounting at ecosystem scale"),
    ("populations", "energyflow", "soft", "Trophic supply limits population size"),
    ("community", "populations", "hard", "Interactions are between populations"),
    ("biodiversity", "community", "hard", "Diversity is a property of the community"),
]


def main():
    n = len(TOPICS)
    ids = [t[0] for t in TOPICS]
    assert len(ids) == len(set(ids))
    indeg = {PREFIX + t[0]: 0 for t in TOPICS}
    for t, p, s, r in EDGES:
        if p.startswith(PREFIX):
            indeg[PREFIX + t] += 1
    topics = []
    for (tid, typ, dom, name, a0, a1, codes, desc, ev, prompt) in TOPICS:
        topics.append({
            "id": PREFIX + tid, "type": typ, "subject": "Science", "domain": dom,
            "name": name, "description": desc,
            "centrality": round(indeg[PREFIX + tid] / (n - 1), 4),
            "evidence": ev, "assessmentPrompt": prompt,
            "standards": ["ap-biology:" + c for c in codes],
            "ageRangeStart": a0, "ageRangeEnd": a1,
        })
    deps = [{"topicId": PREFIX + t, "prerequisiteId": p if p.startswith("mt_") else PREFIX + p,
             "strength": s, "reason": r} for t, p, s, r in EDGES]

    tp = {"version": "hs-v1",
          "note": "Biology（Grade 9-12）扩展层，subject 沿用上游的 Science；锚点用 AP Biology（U1-U8）"
                  "的单元编号，池在 data/marble_hs/standards_precollege_science.json。id 前缀 mtx_bio_。"
                  "生成 scripts/author_marble_hs_biology.py。",
          "base": {"repo": "https://github.com/withmarbleapp/os-taxonomy", "file": "data/topics.json",
                   "sha256": BASE_SHA, "topicCount": 1810, "edgeCount": 3796},
          "topicCount": len(topics), "topics": topics}
    dp = {"version": "hs-v1",
          "note": "Biology 扩展层先修边；指向 mt_ 的边是接缝。",
          "baseSha256": BASE_SHA, "edgeCount": len(deps), "dependencies": deps}
    os.makedirs(OUT, exist_ok=True)
    for payload, name in ((tp, "topics_hs_biology.json"), (dp, "dependencies_hs_biology.json")):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print("Biology topics %d edges %d" % (len(topics), len(deps)))


if __name__ == "__main__":
    main()
