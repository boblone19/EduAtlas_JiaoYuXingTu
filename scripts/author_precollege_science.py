# -*- coding: utf-8 -*-
"""预科锚点池（理科 + 计算机）：AP Physics 1 / 2、AP Chemistry、AP Biology、
AP Computer Science A、AP CS Principles。

为什么需要它：Marble 上游 21 套课标里，科学止于初中——NGSS 只有 K-5(78) 与 MS(59)，
安大略科学与技术只到 G8(449)，UK NC 只到 KS3(14 岁)，ACARA 只到 6 年级；计算更没有
任何 ≥14 岁的课标（UK Computing 到 KS3、ACARA Digital Technologies 到 6 年级、
cbse-ctai 是 Classes III-V）。所以高中科学/计算的锚点只能像数学那样按预科大纲的
**单元编号**自建（口径同 D-338）：

  code      <curriculum>:<unit>/<slug>，例 ap-physics-1:U3/work-energy-theorem
  unit      单元名（公开大纲的单元序号与单元名，属公开事实）
  title     条目短名，本项目自写；不复制大纲的 learning objective 原文
  age       该单元通常落在的年龄（用来过年龄闸门的参考，不参与判带）

生成：python scripts/author_precollege_science.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "marble_hs", "standards_precollege_science.json")

# (curriculum slug, name, sourceUrl, [(unit, unit_title, age, [(slug, title)])])
CURRICULA = [
    ("ap-physics-1", "AP Physics 1: Algebra-Based (College Board, Fall 2024 framework)",
     "https://apstudents.collegeboard.org/courses/ap-physics-1-algebra-based", [
        ("U1", "Unit 1 Kinematics", 15, [
            ("scalars-vectors-1d", "Scalars and vectors in one dimension; sign conventions"),
            ("displacement-velocity", "Displacement, velocity and acceleration as vectors"),
            ("motion-graphs", "Representing motion with position, velocity and acceleration graphs"),
            ("reference-frames", "Reference frames and relative motion"),
            ("projectile-2d", "Vectors and projectile motion in two dimensions"),
        ]),
        ("U2", "Unit 2 Force and Translational Dynamics", 15, [
            ("systems-center-of-mass", "Systems, internal versus external forces, centre of mass"),
            ("free-body-diagrams", "Forces as interactions; free-body diagrams"),
            ("newtons-laws", "Newton's first, second and third laws applied to systems"),
            ("tension", "Tension in ideal and non-ideal strings"),
            ("gravitation", "Newton's law of gravitation, weight and apparent weight"),
            ("friction", "Static and kinetic friction; slipping and sliding"),
            ("spring-force", "Hooke's law and spring forces"),
            ("circular-motion", "Uniform circular motion, centripetal acceleration, vertical loops"),
        ]),
        ("U3", "Unit 3 Work, Energy and Power", 16, [
            ("work", "Work done by a force, including variable forces"),
            ("kinetic-potential", "Translational kinetic energy and potential energy"),
            ("work-energy-theorem", "Work-energy theorem and energy bar charts"),
            ("conservation-energy", "Conservation of energy in open and closed systems"),
            ("power", "Power as the rate of energy transfer"),
        ]),
        ("U4", "Unit 4 Linear Momentum", 16, [
            ("momentum-impulse", "Linear momentum and impulse; force-time graphs"),
            ("change-momentum", "Representing and calculating changes in momentum"),
            ("conservation-momentum", "Conservation of linear momentum in systems"),
            ("collisions", "Elastic and inelastic collisions in one and two dimensions"),
        ]),
        ("U5", "Unit 5 Torque and Rotational Dynamics", 16, [
            ("rotational-kinematics", "Angular displacement, velocity and acceleration"),
            ("linear-rotational", "Connecting linear and rotational quantities"),
            ("torque", "Torque as a vector; lever arms and rotational equilibrium"),
            ("rotational-inertia", "Rotational inertia of extended bodies"),
            ("rotational-newton2", "Newton's second law in rotational form"),
        ]),
        ("U6", "Unit 6 Energy and Momentum of Rotating Systems", 17, [
            ("rotational-ke", "Rotational kinetic energy"),
            ("torque-work", "Rotational work and power"),
            ("angular-momentum", "Angular momentum and angular impulse"),
            ("conservation-angular", "Conservation of angular momentum"),
            ("rolling", "Rolling without slipping"),
            ("orbits", "Motion of orbiting satellites"),
        ]),
        ("U7", "Unit 7 Oscillations", 17, [
            ("shm-definition", "Defining simple harmonic motion"),
            ("period-frequency", "Frequency and period of simple harmonic oscillators"),
            ("representing-shm", "Representing and analysing simple harmonic motion"),
            ("shm-energy", "Energy of simple harmonic oscillators"),
        ]),
        ("U8", "Unit 8 Fluids", 17, [
            ("density-pressure", "Internal structure, density and pressure in fluids"),
            ("fluids-fbd", "Forces on and within fluids; free-body diagrams for fluids"),
            ("buoyancy", "Buoyancy and Archimedes' principle"),
            ("fluid-energy", "Conservation of energy in fluid flow (Bernoulli)"),
            ("continuity", "Conservation of mass flow rate and continuity"),
        ]),
    ]),
    ("ap-physics-2", "AP Physics 2: Algebra-Based (College Board, Fall 2024 framework)",
     "https://apstudents.collegeboard.org/courses/ap-physics-2-algebra-based", [
        ("U9", "Unit 9 Thermodynamics", 16, [
            ("thermo-systems", "Thermodynamic systems and state variables"),
            ("ideal-gas-law", "Pressure, thermal equilibrium and the ideal gas law"),
            ("thermo-collisions", "Kinetic theory: temperature and pressure from collisions"),
            ("heat-transfer", "Heat, energy transfer and thermal equilibrium"),
            ("first-law", "The first law of thermodynamics and thermodynamic processes"),
            ("entropy", "Probability, entropy and the second law"),
        ]),
        ("U10", "Unit 10 Electric Force, Field and Potential", 16, [
            ("charge", "Electric charge and conservation of charge"),
            ("charge-distribution", "Charging by friction, conduction and induction"),
            ("electric-force-fbd", "Coulomb's law; electric free-body diagrams"),
            ("electric-field", "Electric fields and field lines"),
            ("electric-flux", "Electric flux and Gauss's law reasoning"),
            ("electric-potential", "Electric potential energy and potential difference"),
        ]),
        ("U11", "Unit 11 Electric Circuits", 16, [
            ("current-resistance", "Current, resistivity and resistance"),
            ("ohm", "Ohm's law and resistor combinations"),
            ("capacitance", "Capacitance and energy stored in capacitors"),
            ("kirchhoff-loop", "Kirchhoff's loop rule"),
            ("kirchhoff-junction", "Kirchhoff's junction rule and charge conservation"),
            ("dc-circuits", "Compound direct-current circuits and meters"),
        ]),
        ("U12", "Unit 12 Magnetism and Electromagnetism", 17, [
            ("magnetic-fields", "Magnetic fields and magnetic dipole moments"),
            ("magnetic-force", "Forces on moving charges and current-carrying wires"),
            ("magnetic-flux", "Magnetic flux"),
            ("induction", "Electromagnetic induction, Faraday's law and Lenz's law"),
        ]),
        ("U13", "Unit 13 Geometric Optics", 17, [
            ("reflection-refraction", "Reflection, refraction and absorption"),
            ("images", "Images formed by lenses and mirrors; ray diagrams"),
        ]),
        ("U14", "Unit 14 Waves, Sound and Physical Optics", 17, [
            ("periodic-waves", "Periodic waves: amplitude, wavelength, period, frequency"),
            ("em-waves", "Electromagnetic waves and the spectrum"),
            ("sound", "Sound as a pressure wave"),
            ("doppler", "The Doppler effect"),
            ("interference", "Interference and diffraction"),
        ]),
        ("U15", "Unit 15 Modern Physics", 17, [
            ("radioactive-decay", "Radioactive decay, half-life and nuclear change"),
            ("mass-energy", "Mass-energy equivalence in nuclear processes"),
            ("photoelectric", "The photoelectric effect and photon energy"),
            ("atomic-spectra", "Atomic energy levels and emission spectra"),
            ("wave-particle", "Wave-particle duality and de Broglie wavelength"),
        ]),
    ]),
    ("ap-chemistry", "AP Chemistry (College Board, Fall 2020 CED)", [
        ("U1", "Unit 1 Atomic Structure and Properties", 15, [
            ("moles-molar-mass", "Moles and molar mass"),
            ("mass-spectrometry", "Mass spectrometry of elements"),
            ("elemental-composition", "Percent composition and empirical formulas"),
            ("mixtures", "Composition of mixtures"),
            ("electron-configuration", "Atomic structure and electron configuration"),
            ("periodic-trends", "Periodic trends and Coulomb's law reasoning"),
            ("photoelectron", "Photoelectron spectroscopy"),
        ]),
        ("U2", "Unit 2 Compound Structure and Properties", 15, [
            ("bond-types", "Types of chemical bonds"),
            ("intramolecular-energy", "Intramolecular force and potential energy curves"),
            ("ionic-solids", "Structure of ionic solids"),
            ("metals-alloys", "Structure of metals and alloys"),
            ("lewis-diagrams", "Lewis diagrams and octet exceptions"),
            ("resonance-formal-charge", "Resonance structures and formal charge"),
            ("vsepr", "VSEPR and hybridization; molecular geometry"),
        ]),
        ("U3", "Unit 3 Properties of Substances and Mixtures", 16, [
            ("intermolecular-forces", "Intermolecular forces and their relative strength"),
            ("states", "Solids, liquids and gases; phase diagrams"),
            ("kinetic-molecular", "Kinetic molecular theory and deviation from ideality"),
            ("solutions", "Solutions, mixtures and solubility"),
            ("photons", "Properties of photons and Beer-Lambert law"),
            ("spectroscopy", "Spectroscopy and chromatography as separation and analysis"),
        ]),
        ("U4", "Unit 4 Chemical Reactions", 15, [
            ("reaction-intro", "Introduction to chemical reactions and equations"),
            ("net-ionic", "Net ionic equations"),
            ("representations", "Particulate and symbolic representations of reactions"),
            ("phys-chem-change", "Physical versus chemical changes"),
            ("stoichiometry", "Stoichiometry and limiting reactants"),
            ("reaction-types", "Precipitation, acid-base and oxidation-reduction reactions"),
        ]),
        ("U5", "Unit 5 Kinetics", 16, [
            ("reaction-rate", "Measuring reaction rate"),
            ("rate-law", "Rate law and reaction order from data"),
            ("elementary-reactions", "Elementary reactions and rate-determining steps"),
            ("collision-model", "Collision model and activation energy"),
            ("mechanisms", "Multi-step mechanisms and energy profiles"),
            ("catalysis", "Catalysis, homogeneous and heterogeneous"),
        ]),
        ("U6", "Unit 6 Thermochemistry", 16, [
            ("endo-exo", "Endothermic and exothermic processes"),
            ("heat-equilibrium", "Heat transfer and thermal equilibrium"),
            ("calorimetry", "Heat capacity and calorimetry"),
            ("phase-energy", "Energy of phase changes"),
            ("enthalpy", "Enthalpy of reaction and of formation"),
            ("hess", "Hess's law and enthalpy cycles"),
        ]),
        ("U7", "Unit 7 Equilibrium", 17, [
            ("equilibrium-intro", "Reversible reactions and dynamic equilibrium"),
            ("reaction-quotient", "Reaction quotient Q and equilibrium constant K"),
            ("k-calculations", "Calculating K and equilibrium concentrations"),
            ("representations-equilibrium", "Particulate representations of equilibrium"),
            ("le-chatelier", "Le Châtelier's principle and disturbance of equilibrium"),
            ("solubility", "Solubility equilibria, common-ion effect and pH"),
        ]),
        ("U8", "Unit 8 Acids and Bases", 17, [
            ("acids-bases-intro", "Brønsted-Lowry acids and bases"),
            ("ph-poh", "pH and pOH of strong acids and bases"),
            ("weak-acid", "Weak acid and base equilibria; Ka and Kb"),
            ("buffers", "Buffer composition and buffer capacity"),
            ("titrations", "Acid-base titrations and titration curves"),
            ("molecular-structure-acids", "Molecular structure and acid strength"),
        ]),
        ("U9", "Unit 9 Thermodynamics and Electrochemistry", 17, [
            ("gibbs", "Gibbs free energy and thermodynamic favouring"),
            ("kinetic-control", "Thermodynamic versus kinetic control"),
            ("galvanic-cells", "Galvanic cells and cell potential"),
            ("electrolysis", "Electrolysis and electrolytic cells"),
            ("faraday", "Faraday's law and quantitative electrochemistry"),
        ]),
    ]),
    ("ap-biology", "AP Biology (College Board, Fall 2025 framework)", [
        ("U1", "Unit 1 Chemistry of Life", 15, [
            ("water-hbonding", "Structure of water and hydrogen bonding"),
            ("elements-life", "Elements of life and macromolecule composition"),
            ("macromolecules", "Dehydration synthesis and hydrolysis of polymers"),
            ("carbohydrates-lipids", "Structure and function of carbohydrates and lipids"),
            ("proteins", "Protein structure levels and folding"),
            ("nucleic-acids", "Nucleic acid structure and directionality"),
        ]),
        ("U2", "Unit 2 Cells", 15, [
            ("cellular-structure", "Organelles and cellular structures"),
            ("cell-size", "Cell size and surface area to volume ratio"),
            ("membrane-transport", "Plasma membrane and transport mechanisms"),
            ("osmoregulation", "Osmosis, tonicity and regulatory mechanisms"),
            ("compartmentalization", "Cellular compartmentalization"),
        ]),
        ("U3", "Unit 3 Cellular Energetics", 16, [
            ("enzymes", "Enzyme structure, kinetics and regulation"),
            ("cellular-energy", "Cellular energy and ATP coupling"),
            ("photosynthesis", "Photosynthesis: light reactions and Calvin cycle"),
            ("respiration", "Cellular respiration and fermentation"),
        ]),
        ("U4", "Unit 4 Cell Communication and Cell Cycle", 16, [
            ("cell-communication", "Local and long-distance cell signalling"),
            ("signal-transduction", "Signal transduction pathways and second messengers"),
            ("feedback", "Feedback and homeostatic regulation"),
            ("cell-cycle", "Cell cycle phases and checkpoints"),
        ]),
        ("U5", "Unit 5 Heredity", 16, [
            ("meiosis", "Meiosis and sources of genetic diversity"),
            ("mendelian", "Mendelian genetics and probability"),
            ("non-mendelian", "Non-Mendelian inheritance patterns"),
            ("environment-phenotype", "Environmental effects on phenotype"),
            ("chi-square", "Chi-square analysis of genetic data"),
        ]),
        ("U6", "Unit 6 Gene Expression and Regulation", 17, [
            ("dna-rna", "DNA and RNA structure"),
            ("replication", "DNA replication and its enzymes"),
            ("transcription", "Transcription and RNA processing"),
            ("translation", "Translation and the genetic code"),
            ("gene-regulation", "Regulation of gene expression in prokaryotes and eukaryotes"),
            ("mutations", "Mutations and their phenotypic consequences"),
            ("biotechnology", "Biotechnology: PCR, gel electrophoresis, sequencing"),
        ]),
        ("U7", "Unit 7 Natural Selection", 17, [
            ("selection-evidence", "Evidence for evolution and artificial selection"),
            ("hardy-weinberg", "Hardy-Weinberg equilibrium and allele frequencies"),
            ("phylogeny", "Phylogenetic trees and shared characters"),
            ("speciation", "Speciation and reproductive isolation"),
            ("common-ancestry", "Common ancestry and continuing evolution"),
        ]),
        ("U8", "Unit 8 Ecology", 17, [
            ("energy-flow", "Energy flow and trophic efficiency"),
            ("biogeochemical", "Biogeochemical cycles"),
            ("population-ecology", "Population growth and carrying capacity"),
            ("community", "Community interactions and succession"),
            ("biodiversity", "Biodiversity and ecosystem resilience"),
        ]),
    ]),
    ("ap-cs-a", "AP Computer Science A (College Board, Fall 2020 CED)", [
        ("U1", "Unit 1 Primitive Types", 14, [
            ("variables-types", "Variables, primitive types and literals"),
            ("arithmetic", "Arithmetic operators, integer division and casting"),
            ("output", "Printing and string concatenation"),
        ]),
        ("U2", "Unit 2 Using Objects", 14, [
            ("objects-methods", "Creating objects and calling methods"),
            ("string-methods", "String methods and immutability"),
            ("wrapper-math", "Wrapper classes and the Math class"),
        ]),
        ("U3", "Unit 3 Boolean Expressions and if Statements", 14, [
            ("boolean-logic", "Boolean expressions, relational and logical operators"),
            ("if-else", "if, else if and nested conditionals"),
            ("equivalent-logic", "Equivalent boolean expressions and De Morgan's laws"),
        ]),
        ("U4", "Unit 4 Iteration", 15, [
            ("while-loops", "while loops and loop control"),
            ("for-loops", "for loops and standard loop patterns"),
            ("nested-loops", "Nested iteration and algorithm tracing"),
        ]),
        ("U5", "Unit 5 Writing Classes", 15, [
            ("class-design", "Class design, instance variables and constructors"),
            ("accessors-mutators", "Accessor and mutator methods; encapsulation"),
            ("static", "Static variables and methods"),
            ("references", "Object references, aliasing and null"),
        ]),
        ("U6", "Unit 6 Array", 15, [
            ("array-basics", "Array declaration, initialisation and traversal"),
            ("array-algorithms", "Standard array algorithms: sum, max, search"),
            ("array-mutation", "Mutating arrays and passing arrays to methods"),
        ]),
        ("U7", "Unit 7 ArrayList", 16, [
            ("arraylist-basics", "ArrayList methods and traversal"),
            ("arraylist-remove", "Removing elements while traversing"),
            ("arraylist-algorithms", "Algorithms on ArrayLists and wrapper types"),
        ]),
        ("U8", "Unit 8 2D Array", 16, [
            ("2d-traversal", "2D array traversal by row and by column"),
            ("2d-algorithms", "Algorithms on 2D arrays"),
        ]),
        ("U9", "Unit 9 Inheritance", 17, [
            ("inheritance", "Superclasses, subclasses and the super keyword"),
            ("polymorphism", "Polymorphism and dynamic method dispatch"),
            ("abstract-interfaces", "Abstract classes and interfaces"),
        ]),
        ("U10", "Unit 10 Recursion", 17, [
            ("recursive-methods", "Recursive methods and base cases"),
            ("recursive-search-sort", "Recursive searching and sorting"),
        ]),
    ]),
    ("ap-cs-principles", "AP Computer Science Principles (College Board, Fall 2020 CED)", [
        ("U1", "Unit 1 Creative Development", 14, [
            ("collaboration", "Collaboration tools and pair programming"),
            ("program-design", "Program design, documentation and iterative development"),
        ]),
        ("U2", "Unit 2 Data", 15, [
            ("binary-representation", "Binary representation of numbers, text and images"),
            ("data-compression", "Lossless and lossy compression"),
            ("data-analysis", "Extracting information from data sets and metadata"),
        ]),
        ("U3", "Unit 3 Algorithms and Programming", 15, [
            ("abstractions", "Procedures and abstractions"),
            ("control-flow", "Sequencing, selection and iteration"),
            ("algorithms", "Algorithm efficiency and search/sort"),
            ("simulation", "Modelling and simulation"),
        ]),
        ("U4", "Unit 4 Computer Systems and Networks", 16, [
            ("hardware", "Computing systems, hardware and the internet"),
            ("networks", "Networks, protocols and fault tolerance"),
            ("security", "Cyber security, encryption and authentication"),
        ]),
        ("U5", "Unit 5 Impact of Computing", 16, [
            ("digital-divide", "Equity, access and the digital divide"),
            ("legal-ethical", "Legal and ethical use of data and software"),
            ("responsible-computing", "Responsible computing and unintended consequences"),
        ]),
    ]),
]


def main():
    out = {
        "version": "hs-v1",
        "note": "预科（pre-college）锚点池 · 理科与计算机。Marble 上游的科学课标止于初中、"
                "计算课标止于 KS3 / 6 年级，高中段没有可挂的码；本文件按公开预科大纲的"
                "【单元编号】建锚（AP Physics 1/2、AP Chemistry、AP Biology 用 College Board "
                "的 CED 单元，AP CSA / CSP 同），条目短名由本项目自写，不复制大纲原文，"
                "也不虚构官方细目号。code 形如 <curriculum>:<unit>/<slug>。数学的预科池"
                "另在 standards_precollege.json。",
        "curricula": [],
    }
    total = 0
    for item in CURRICULA:
        slug, name, url = item[0], item[1], (item[2] if len(item) == 4 else None)
        units = item[3] if len(item) == 4 else item[2]
        topics = []
        for u, utitle, age, codes in units:
            for cs, title in codes:
                topics.append({"code": "%s/%s" % (u, cs), "unit": utitle,
                               "title": title, "age": age})
        c = {"slug": slug, "name": name, "version": "2024-25",
             "license": "公开课程大纲的单元编号；条目短名本项目自写",
             "topics": topics}
        if url:
            c["sourceUrl"] = url
        out["curricula"].append(c)
        total += len(topics)
        print("%-18s %3d codes  %2d units" % (slug, len(topics), len(units)))
    out["codeCount"] = total
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("total %d codes -> %s" % (total, os.path.basename(OUT)))


if __name__ == "__main__":
    main()
