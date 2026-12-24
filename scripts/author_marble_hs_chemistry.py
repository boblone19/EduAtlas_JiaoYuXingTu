# -*- coding: utf-8 -*-
"""Marble 高中扩展层 · Chemistry（Grade 9-12）账本。

锚点用 AP Chemistry 的单元编号（U1-U9），池在 data/marble_hs/standards_precollege_science.json
（scripts/author_precollege_science.py）。Marble 上游没有任何高中化学锚点（D-347 已实测）。

domain：Matter & Materials（结构/键/态）、Energy（热化学）复用上游既有域；
Chemical Reactions 是新增域——反应、动力学、平衡、酸碱、电化学在上游小学口径里
只能塞进 Matter & Materials，会让盘上的族标签说谎。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "marble_hs")
BASE_SHA = "f81676d305ecdaaff44e958747dc454c225debd431ecfd6a56c88ba0e12cf63e"
PREFIX = "mtx_chm_"

MM = "Matter & Materials"
CR = "Chemical Reactions"
EN = "Energy"

TOPICS = [
    # ---------------- U1 原子结构与性质 ----------------
    ("mole", "PROCEDURAL", MM, "The Mole and Molar Mass", 14, 15, ["U1/moles-molar-mass"],
     "Convert between particles, moles and grams using Avogadro's number and molar mass, and use the mole as the counting unit that every later stoichiometry calculation rests on.",
     ["Find the molar mass of a compound from its formula",
      "Convert 18 g of water into moles and into molecules"],
     "Can {{name}} move between grams, moles and particles without losing the unit?"),
    ("mixtures", "CONCEPTUAL", MM, "Pure Substances, Mixtures and Separation", 14, 15, ["U1/mixtures"],
     "Distinguish elements, compounds and mixtures at the particle level, and choose a separation method (filtration, distillation, chromatography) from the physical difference it exploits.",
     ["Classify salt water, air and brass as mixture or compound",
      "Pick a method to separate sand from salty water and say why"],
     "Can {{name}} justify a separation method from the property difference it uses?"),
    ("econfig", "CONCEPTUAL", MM, "Electron Configuration and the Periodic Table", 15, 16, ["U1/electron-configuration"],
     "Write electron configurations for atoms and ions, and read the position of an element in the periodic table as a statement about its outer electrons.",
     ["Write the configuration of a neutral chlorine atom and of Cl-",
      "Explain why group 1 metals all form 1+ ions"],
     "Can {{name}} turn a periodic-table position into an electron configuration and back?"),
    ("ptrends", "CONCEPTUAL", MM, "Periodic Trends from Coulombic Reasoning", 15, 16, ["U1/periodic-trends"],
     "Explain the trends in atomic radius, ionisation energy and electronegativity as the net result of nuclear charge, shielding and distance, rather than as facts to memorise.",
     ["Rank Na, Mg, Al by first ionisation energy and justify it",
      "Explain why radius shrinks across a period but grows down a group"],
     "Can {{name}} explain a trend with charge and distance instead of reciting it?"),
    ("empirical", "PROCEDURAL", MM, "Percent Composition and Empirical Formulas", 15, 16, ["U1/elemental-composition"],
     "Turn mass data into percent composition, then into an empirical formula and finally a molecular formula using the molar mass.",
     ["Derive an empirical formula from a combustion analysis",
      "Explain why the empirical formula alone cannot fix the molecular formula"],
     "Can {{name}} get from mass percents to a formula and say what extra data it needed?"),
    ("massspec", "PROCEDURAL", MM, "Mass Spectrometry and Isotopes", 15, 16, ["U1/mass-spectrometry"],
     "Read a mass spectrum as a set of isotope masses with abundances, and compute the average atomic mass that the periodic table reports.",
     ["Compute average atomic mass from two isotope peaks",
      "Explain why a mass spectrum of a compound shows fragments"],
     "Can {{name}} read abundances off a spectrum and turn them into an average mass?"),
    ("pes", "CONCEPTUAL", MM, "Photoelectron Spectroscopy and Shell Structure", 16, 17, ["U1/photoelectron"],
     "Interpret a photoelectron spectrum as binding energies of electrons in different subshells, and link peak positions and areas to configuration and shielding.",
     ["Match three PES peaks to 1s, 2s and 2p electrons",
      "Explain why the 2p peak sits at higher binding energy than 2s across a period"],
     "Can {{name}} read subshell structure off a PES spectrum?"),

    # ---------------- U2 化合物结构与性质 ----------------
    ("bondtypes", "CONCEPTUAL", MM, "Ionic, Covalent and Metallic Bonding", 15, 16, ["U2/bond-types"],
     "Decide whether a pair of elements will bond ionically, covalently or metallically from electronegativity difference and electron transfer or sharing, and predict the resulting class of substance.",
     ["Classify the bonding in NaCl, CO2 and copper",
      "Predict whether a bond between two given elements is polar covalent"],
     "Can {{name}} predict the bond type and the kind of substance it produces?"),
    ("ionic", "CONCEPTUAL", MM, "Lattice Structure of Ionic Solids", 15, 16, ["U2/ionic-solids"],
     "Describe an ionic solid as a lattice of alternating ions, and connect lattice energy and ion charge to melting point and solubility.",
     ["Explain why MgO melts far above NaCl",
      "Sketch the arrangement of ions in a simple cubic lattice"],
     "Can {{name}} link ion charge and size to the properties of the solid?"),
    ("metals", "CONCEPTUAL", MM, "Metals, Alloys and Their Properties", 15, 16, ["U2/metals-alloys"],
     "Explain metallic bonding as a sea of delocalised electrons, and use it to account for conductivity, malleability and the effect of alloying.",
     ["Explain why copper conducts but salt water conducts only when liquid",
      "Explain why steel is harder than pure iron"],
     "Can {{name}} explain a metal property from its delocalised electrons?"),
    ("lewis", "PROCEDURAL", MM, "Lewis Diagrams and the Octet Rule", 15, 16, ["U2/lewis-diagrams"],
     "Draw Lewis diagrams for molecules and polyatomic ions, place lone pairs correctly, and recognise the common exceptions to the octet rule.",
     ["Draw the Lewis diagram of NH3 and of the ammonium ion",
      "Identify a molecule that is electron deficient"],
     "Can {{name}} draw a valid Lewis diagram and check the valence-electron count?"),
    ("resonance", "CONCEPTUAL", MM, "Resonance and Formal Charge", 16, 17, ["U2/resonance-formal-charge"],
     "Decide between competing Lewis structures with formal charge, and explain resonance as a single delocalised description rather than rapidly switching structures.",
     ["Choose the preferred structure of CO2 by formal charge",
      "Explain why all three N-O bonds in nitrate are equal"],
     "Can {{name}} use formal charge to pick a structure and explain resonance?"),
    ("vsepr", "PROCEDURAL", MM, "Molecular Geometry and Hybridisation", 16, 17, ["U2/vsepr"],
     "Predict molecular shape and approximate bond angles from electron-domain geometry, and relate the shape to polarity and hybridisation.",
     ["Predict the shape and polarity of H2O and of CO2",
      "Explain why CH4 is tetrahedral but NH3 is pyramidal"],
     "Can {{name}} go from a formula to a shape and then to a polarity judgement?"),
    ("bondenergy", "CONCEPTUAL", MM, "Bond Energy and Potential Energy Curves", 16, 17, ["U2/intramolecular-energy"],
     "Read a potential-energy curve for a bond, identify the equilibrium length and well depth, and use bond energies to estimate whether a reaction releases or absorbs energy.",
     ["Read bond length and bond energy off a curve",
      "Estimate the enthalpy change of a reaction from bond energies"],
     "Can {{name}} read a bond-energy curve and use it to sign an energy change?"),

    # ---------------- U3 物质性质 ----------------
    ("imf", "CONCEPTUAL", MM, "Intermolecular Forces and Their Strength", 16, 17, ["U3/intermolecular-forces"],
     "Rank London dispersion, dipole-dipole and hydrogen-bonding forces for given substances, and use the ranking to predict boiling point and solubility.",
     ["Rank CH4, HCl and H2O by boiling point and justify it",
      "Explain why ice is less dense than liquid water"],
     "Can {{name}} name the dominant intermolecular force and predict a physical property from it?"),
    ("states", "CONCEPTUAL", MM, "States of Matter and Phase Diagrams", 16, 17, ["U3/states"],
     "Read a phase diagram for the conditions under which each state is stable, and interpret melting, boiling and sublimation as moves across its boundaries.",
     ["Locate the normal boiling point on a phase diagram",
      "Explain why CO2 sublimes at room pressure"],
     "Can {{name}} read a phase diagram and predict what happens when conditions change?"),
    ("kmt", "CONCEPTUAL", MM, "Kinetic Molecular Theory and Gas Behaviour", 16, 17, ["U3/kinetic-molecular"],
     "Explain pressure and temperature with the kinetic molecular model, and say which assumptions break down for real gases at high pressure or low temperature.",
     ["Explain pressure in terms of particle collisions",
      "Say why a real gas deviates from the ideal law near condensation"],
     "Can {{name}} explain a gas law from particle motion and name where the model fails?"),
    ("solutions", "PROCEDURAL", MM, "Solutions, Solubility and Concentration", 16, 17, ["U3/solutions"],
     "Prepare and describe solutions in molarity, and predict whether a solute will dissolve from like-dissolves-like and from the energetics of the process.",
     ["Compute the molarity of a solution made from a given mass",
      "Predict whether iodine dissolves better in water or in hexane"],
     "Can {{name}} compute a concentration and predict solubility from structure?"),
    ("beer", "PROCEDURAL", MM, "Light Absorption and the Beer-Lambert Law", 16, 17, ["U3/photons"],
     "Relate the colour absorbed by a solution to photon energy and concentration, and use absorbance to find an unknown concentration.",
     ["Explain why a blue solution absorbs red light",
      "Use a calibration line to find a concentration from absorbance"],
     "Can {{name}} connect colour, photon energy and concentration quantitatively?"),
    ("spectroscopy", "PROCEDURAL", MM, "Spectroscopy and Chromatography as Analysis", 16, 17, ["U3/spectroscopy"],
     "Choose between spectroscopic and chromatographic evidence for a composition question, and state what each method can and cannot establish.",
     ["Decide which method identifies the ions in a water sample",
      "Explain what an Rf value does and does not tell you"],
     "Can {{name}} pick an analysis method and say what its result proves?"),

    # ---------------- U4 化学反应 ----------------
    ("change", "CONCEPTUAL", CR, "Physical versus Chemical Change", 14, 15, ["U4/phys-chem-change"],
     "Separate a physical change from a chemical one by the evidence available, and explain why a change of state or of shape is not a new substance.",
     ["Classify dissolving, burning and melting",
      "Say what evidence would settle an ambiguous case"],
     "Can {{name}} justify a change as physical or chemical from evidence, not from appearance?"),
    ("reactions", "PROCEDURAL", CR, "Writing and Balancing Chemical Equations", 15, 16, ["U4/reaction-intro"],
     "Write a skeleton equation for a described reaction, balance it by atom conservation, and add state symbols that match the conditions.",
     ["Balance a combustion equation",
      "Add state symbols to a precipitation reaction"],
     "Can {{name}} balance an equation and check that every element is conserved?"),
    ("netionic", "PROCEDURAL", CR, "Net Ionic Equations and Spectator Ions", 15, 16, ["U4/net-ionic"],
     "Turn a full ionic equation into a net ionic equation by removing spectator ions, and use solubility rules to decide what precipitates.",
     ["Write the net ionic equation for a precipitation reaction",
      "Identify the spectator ions in an acid-carbonate reaction"],
     "Can {{name}} strip an equation to the species that actually change?"),
    ("stoich", "PROCEDURAL", CR, "Stoichiometry and Limiting Reactants", 15, 16, ["U4/stoichiometry"],
     "Use mole ratios from a balanced equation to compute expected product mass, identify the limiting reactant, and report percent yield.",
     ["Find the limiting reactant when two masses are given",
      "Compute the theoretical and percent yield of a product"],
     "Can {{name}} find the limiting reactant and defend the yield calculation?"),
    ("particulate", "CONCEPTUAL", CR, "Particulate Representations of Reactions", 15, 16, ["U4/representations"],
     "Translate between a particle diagram, a formula equation and a written description of the same reaction, keeping counts and identities consistent.",
     ["Draw the particles before and after a reaction",
      "Spot the particle diagram that cannot represent the given equation"],
     "Can {{name}} read a particle picture as a chemical equation?"),
    ("rxtypes", "CONCEPTUAL", CR, "Precipitation, Acid-Base and Redox Reactions", 16, 17, ["U4/reaction-types"],
     "Classify a reaction as precipitation, acid-base or oxidation-reduction, assign oxidation states, and identify what is oxidised and what is reduced.",
     ["Assign oxidation states in a redox reaction and name the oxidising agent",
      "Decide whether a given reaction is acid-base or redox"],
     "Can {{name}} classify a reaction and track the electrons in it?"),

    # ---------------- U5 动力学 ----------------
    ("rate", "PROCEDURAL", CR, "Measuring Reaction Rate", 16, 17, ["U5/reaction-rate"],
     "Measure a reaction rate from changing concentration, mass or gas volume, and express it per unit time with the sign convention for reactants and products.",
     ["Compute an average rate from concentration-time data",
      "Explain why rate usually falls as the reaction proceeds"],
     "Can {{name}} measure a rate and say what it is a rate of?"),
    ("ratelaw", "PROCEDURAL", CR, "Rate Law and Reaction Order from Data", 16, 17, ["U5/rate-law"],
     "Determine the rate law and overall order from initial-rate data, and use the order to predict how a concentration change alters the rate.",
     ["Find the order in each reactant from three runs",
      "Predict the factor by which rate changes when one concentration doubles"],
     "Can {{name}} extract a rate law from data and use it to predict?"),
    ("elementary", "CONCEPTUAL", CR, "Elementary Steps and the Rate-Determining Step", 16, 17, ["U5/elementary-reactions"],
     "Write the rate law of an elementary step from its molecularity, and use the slowest step of a mechanism to explain the observed overall rate law.",
     ["Write the rate law for a bimolecular elementary step",
      "Identify the rate-determining step from a proposed mechanism"],
     "Can {{name}} connect a mechanism to the rate law it predicts?"),
    ("collision", "CONCEPTUAL", CR, "Collision Model and Activation Energy", 16, 17, ["U5/collision-model"],
     "Explain why only some collisions react, in terms of energy and orientation, and read activation energy and the effect of temperature off an energy profile.",
     ["Explain why a small temperature rise can double a rate",
      "Mark activation energy and ΔH on a profile"],
     "Can {{name}} explain a rate change with collisions and activation energy?"),
    ("mechanism", "CONCEPTUAL", CR, "Multi-step Mechanisms and Energy Profiles", 17, 18, ["U5/mechanisms"],
     "Propose a plausible multi-step mechanism consistent with a rate law, check that it sums to the overall reaction, and match its steps to peaks and intermediates on an energy profile.",
     ["Check that a proposed mechanism sums to the overall equation",
      "Identify intermediates and transition states on a two-step profile"],
     "Can {{name}} test a mechanism against the rate law and the energy profile?"),
    ("catalysis", "CONCEPTUAL", CR, "Catalysis, Homogeneous and Heterogeneous", 16, 17, ["U5/catalysis"],
     "Explain how a catalyst lowers activation energy without changing ΔH or the equilibrium position, and compare homogeneous with heterogeneous catalysis.",
     ["Explain why a catalyst raises both forward and reverse rates",
      "Describe how a solid catalyst surface works"],
     "Can {{name}} explain what a catalyst changes and what it leaves untouched?"),

    # ---------------- U6 热化学 ----------------
    ("enthalpy-sign", "CONCEPTUAL", EN, "Endothermic and Exothermic Processes", 15, 16, ["U6/endo-exo"],
     "Read the sign of ΔH as energy leaving or entering the system, and connect it to the temperature change observed and to the bond-breaking and bond-making account.",
     ["Sign ΔH for a hand warmer and for a cold pack",
      "Explain the temperature change with bonds broken and formed"],
     "Can {{name}} sign an enthalpy change and explain it with bonds?"),
    ("heat", "PROCEDURAL", EN, "Heat Transfer and Thermal Equilibrium", 15, 16, ["U6/heat-equilibrium"],
     "Track heat flow between bodies until thermal equilibrium, and use q = mcΔT with the direction of flow made explicit.",
     ["Compute the final temperature when hot metal meets cool water",
      "Explain why heat flows from hot to cold and stops at equality"],
     "Can {{name}} compute a heat exchange and state which way the energy went?"),
    ("calorimetry", "PROCEDURAL", EN, "Calorimetry and Heat Capacity", 16, 17, ["U6/calorimetry"],
     "Design or read a calorimetry experiment, account for the calorimeter's own heat capacity, and compute the enthalpy change per mole from the temperature data.",
     ["Compute ΔH per mole from a coffee-cup calorimeter run",
      "Explain why a bomb calorimeter is used for combustion"],
     "Can {{name}} get from temperature data to an enthalpy change per mole?"),
    ("phaseenergy", "CONCEPTUAL", EN, "Energy of Phase Changes", 16, 17, ["U6/phase-energy"],
     "Explain why temperature stays constant during a phase change, and compute the energy involved with latent heats on a heating curve.",
     ["Explain the flat portions of a heating curve",
      "Compute the energy to melt a given mass of ice"],
     "Can {{name}} account for the energy that does not raise the temperature?"),
    ("enthalpy", "PROCEDURAL", EN, "Enthalpy of Reaction and of Formation", 16, 17, ["U6/enthalpy"],
     "Compute a reaction enthalpy from enthalpies of formation, and interpret a negative ΔH as an enthalpy decrease of the system.",
     ["Compute ΔH from a table of formation enthalpies",
      "Explain why formation enthalpy of an element is zero"],
     "Can {{name}} build a reaction enthalpy from formation values?"),
    ("hess", "PROCEDURAL", EN, "Hess's Law and Enthalpy Cycles", 16, 17, ["U6/hess"],
     "Combine reactions whose enthalpies are known, reversing and scaling them as needed, to obtain an enthalpy that cannot be measured directly.",
     ["Use Hess's law to get an unmeasurable ΔH",
      "Explain why the path taken does not change the total"],
     "Can {{name}} assemble an enthalpy cycle and add it up correctly?"),

    # ---------------- U7 平衡 ----------------
    ("equil", "CONCEPTUAL", CR, "Reversible Reactions and Dynamic Equilibrium", 16, 17, ["U7/equilibrium-intro"],
     "Describe equilibrium as equal forward and reverse rates with constant concentrations, and explain why the reaction has not stopped.",
     ["Explain why concentrations stay constant at equilibrium",
      "Say whether a system at equilibrium is static"],
     "Can {{name}} describe equilibrium as a balance of rates, not of amounts?"),
    ("qk", "PROCEDURAL", CR, "Reaction Quotient Q and Equilibrium Constant K", 17, 18, ["U7/reaction-quotient"],
     "Write the equilibrium expression for a reaction, compute Q for any composition, and use the comparison of Q with K to decide the direction of net change.",
     ["Write K for a reaction with a solid present",
      "Decide the direction of shift from Q and K"],
     "Can {{name}} compute Q and read the direction from its comparison with K?"),
    ("kcalc", "PROCEDURAL", CR, "Calculating K and Equilibrium Concentrations", 17, 18, ["U7/k-calculations"],
     "Set up an ICE table, solve for the equilibrium concentrations, and compute K from initial and equilibrium data.",
     ["Solve an ICE table for a weak dissociation",
      "Compute K from a measured equilibrium composition"],
     "Can {{name}} build an ICE table and solve it without losing the stoichiometry?"),
    ("equilpart", "CONCEPTUAL", CR, "Particulate Pictures of Equilibrium", 17, 18, ["U7/representations-equilibrium"],
     "Read a particle diagram of a mixture at equilibrium, decide whether it is at equilibrium, and state what the diagram implies about relative rates.",
     ["Decide whether a particle picture shows equilibrium",
      "Explain what a changing particle count implies about Q"],
     "Can {{name}} judge equilibrium from a particle picture rather than from numbers only?"),
    ("lechat", "CONCEPTUAL", CR, "Le Chatelier's Principle and Disturbance", 17, 18, ["U7/le-chatelier"],
     "Predict the direction of shift after a change in concentration, pressure or temperature, and distinguish the effect of a catalyst from a real shift.",
     ["Predict the shift when pressure rises in a gas reaction",
      "Explain why a catalyst does not move the equilibrium position"],
     "Can {{name}} predict a shift and justify it with rates rather than a slogan?"),
    ("ksp", "PROCEDURAL", CR, "Solubility Equilibria and the Common-Ion Effect", 17, 18, ["U7/solubility"],
     "Write Ksp expressions, compute molar solubility, and predict precipitation or the effect of a common ion.",
     ["Compute molar solubility from Ksp",
      "Explain why adding a common ion lowers solubility"],
     "Can {{name}} use Ksp to predict whether a solid will precipitate?"),

    # ---------------- U8 酸碱 ----------------
    ("bronsted", "CONCEPTUAL", CR, "Brønsted-Lowry Acids and Bases", 16, 17, ["U8/acids-bases-intro"],
     "Identify proton donors and acceptors and their conjugate pairs, and explain why water is amphoteric.",
     ["Name the conjugate base of a given acid",
      "Explain why water can act as acid or base"],
     "Can {{name}} spot conjugate pairs and justify amphoteric behaviour?"),
    ("phpoh", "PROCEDURAL", CR, "pH and pOH of Strong Acids and Bases", 16, 17, ["U8/ph-poh"],
     "Convert between hydrogen-ion concentration, pH and pOH for strong acids and bases, and explain the logarithmic scale.",
     ["Compute the pH of a strong acid solution",
      "Explain why a pH change of one unit means a tenfold change"],
     "Can {{name}} move between concentration, pH and pOH for a strong acid or base?"),
    ("ka", "PROCEDURAL", CR, "Weak Acid and Base Equilibria, Ka and Kb", 17, 18, ["U8/weak-acid"],
     "Use Ka or Kb with an ICE table to find the pH of a weak acid or base, and explain why the same concentration gives different pH.",
     ["Compute the pH of a weak acid from Ka",
      "Explain why Ka and Kb multiply to Kw for a conjugate pair"],
     "Can {{name}} use Ka with an ICE table and check the approximation?"),
    ("buffers", "CONCEPTUAL", CR, "Buffers and Buffer Capacity", 17, 18, ["U8/buffers"],
     "Explain how a weak acid and its conjugate base resist pH change, choose a buffer for a target pH, and say what destroys buffer capacity.",
     ["Choose a buffer system for a target pH near 5",
      "Explain why a buffer fails after enough strong acid is added"],
     "Can {{name}} design a buffer and explain its limit?"),
    ("titration", "PROCEDURAL", CR, "Acid-Base Titrations and Curves", 17, 18, ["U8/titrations"],
     "Read a titration curve, locate the equivalence point, choose an indicator, and compute an unknown concentration from titration data.",
     ["Read the equivalence point off a curve",
      "Explain why the equivalence pH differs for weak and strong acids"],
     "Can {{name}} use a titration curve to get a concentration and pick an indicator?"),
    ("acidstructure", "CONCEPTUAL", CR, "Molecular Structure and Acid Strength", 17, 18, ["U8/molecular-structure-acids"],
     "Explain differences in acid strength with bond polarity, conjugate-base stability and resonance, rather than with memorised rankings.",
     ["Explain why HClO4 is stronger than HClO",
      "Use conjugate-base stability to rank two acids"],
     "Can {{name}} explain an acid-strength order from structure?"),

    # ---------------- U9 热力学与电化学 ----------------
    ("gibbs", "CONCEPTUAL", EN, "Gibbs Free Energy and Thermodynamic Favouring", 17, 18, ["U9/gibbs"],
     "Combine ΔH and ΔS into ΔG, predict whether a process is thermodynamically favoured, and find the temperature at which the sign of ΔG changes.",
     ["Sign ΔG for a reaction that is exothermic but entropy-decreasing",
      "Find the crossover temperature where ΔG becomes zero"],
     "Can {{name}} combine enthalpy and entropy and say when a reaction is favoured?"),
    ("kineticcontrol", "CONCEPTUAL", EN, "Thermodynamic versus Kinetic Control", 17, 18, ["U9/kinetic-control"],
     "Explain how a reaction can be thermodynamically favoured yet not observed on a practical timescale, and predict which product dominates under kinetic or thermodynamic conditions.",
     ["Explain why diamond does not turn into graphite at room conditions",
      "Predict the kinetic product when a reaction is run cold"],
     "Can {{name}} separate the favoured product from the fast product?"),
    ("galvanic", "PROCEDURAL", CR, "Galvanic Cells and Cell Potential", 17, 18, ["U9/galvanic-cells"],
     "Build and read a galvanic cell, assign oxidation and reduction half-cells, compute the cell potential from standard reduction potentials, and predict spontaneity.",
     ["Compute the cell potential of a two-metal cell",
      "Say which electrode is the anode and why"],
     "Can {{name}} assemble a cell and get its potential and direction of electron flow?"),
    ("electrolysis", "CONCEPTUAL", CR, "Electrolysis and Electrolytic Cells", 17, 18, ["U9/electrolysis"],
     "Explain electrolysis as a non-spontaneous cell driven by an external supply, and predict the products at each electrode for a given electrolyte.",
     ["Predict the products of electrolysing brine",
      "Explain why electrolysis needs a power source"],
     "Can {{name}} predict electrode products and explain the energy input?"),
    ("faraday", "PROCEDURAL", CR, "Faraday's Law and Quantitative Electrolysis", 17, 18, ["U9/faraday"],
     "Use charge, current and time with Faraday's constant to compute the mass or moles deposited or released at an electrode.",
     ["Compute the mass of metal deposited from current and time",
      "Explain why a two-electron process deposits half as many moles"],
     "Can {{name}} go from current and time to a mass deposited?"),
]

EDGES = [
    # 接缝：指向 base（mt_）
    ("mole", "mt_MBTVB-E-S7", "soft", "Pure substances and mixtures is where counting matter begins"),
    ("mixtures", "mt_U_tJvy3cbB", "hard", "Separating mixtures is the base topic itself"),
    ("econfig", "mt_Sc_SorJhXW", "soft", "Metals versus non-metals is the first contact with element families"),
    ("metals", "mt_Sc_SorJhXW", "hard", "Metals versus non-metals is the base of metallic bonding"),
    ("change", "mt_1hgck6ucII", "hard", "Physical versus chemical change is the base topic itself"),
    ("reactions", "mt_v0K6GRi4ZL", "hard", "Types of chemical reaction is where equations start"),
    ("netionic", "mt_QKRYLwaOU8", "soft", "Acid reactions and salts is the base of ionic equations"),
    ("rxtypes", "mt_zsYW61cn_q", "soft", "The reactivity series is the base of redox judgement"),
    ("rate", "mt_v0K6GRi4ZL", "soft", "Reaction types is where rate questions first appear"),
    ("enthalpy-sign", "mt_UoqUPI_uNz", "hard", "Reactions that release or absorb heat is the base topic"),
    ("heat", "mt_DI1cyAyGyN", "hard", "Q = mcΔT experiments are the base of heat transfer"),
    ("equil", "mt_v0K6GRi4ZL", "soft", "Reaction types is the base of reversible-reaction talk"),
    ("bronsted", "mt_AN2kJE6I0s", "hard", "Acids, alkalis and pH is the base topic"),
    ("gibbs", "mt_UoqUPI_uNz", "soft", "Heat-releasing reactions are the first energy sign"),
    ("stoich", "mt_MBTVB-E-S7", "soft", "Pure substances is where formula mass is first used"),

    # U1
    ("empirical", "mole", "hard", "Percent composition needs the mole"),
    ("massspec", "mole", "soft", "Isotope abundances are mole-scale counting"),
    ("ptrends", "econfig", "hard", "Trends are read off the configuration"),
    ("pes", "econfig", "hard", "PES peaks are subshells already named by configuration"),
    ("massspec", "empirical", "soft", "Fragment masses are read against formulas"),

    # U2
    ("bondtypes", "econfig", "soft", "Outer electrons decide the bond type"),
    ("lewis", "bondtypes", "hard", "Lewis structures encode the shared pair"),
    ("ionic", "bondtypes", "hard", "Lattice structure follows from ionic bonding"),
    ("resonance", "lewis", "hard", "Resonance is a correction to a single Lewis structure"),
    ("vsepr", "lewis", "hard", "Shape is counted from the Lewis diagram"),
    ("bondenergy", "bondtypes", "hard", "Bond energies presuppose a covalent bond"),

    # U3
    ("imf", "vsepr", "hard", "Intermolecular forces need molecular shape and polarity"),
    ("states", "imf", "soft", "Phase behaviour follows the strength of attraction"),
    ("solutions", "imf", "hard", "Solubility is an intermolecular-force question"),
    ("kmt", "states", "soft", "Gas behaviour is one state's particle account"),
    ("beer", "econfig", "soft", "Absorption is an electronic transition"),
    ("spectroscopy", "beer", "hard", "Quantitative analysis builds on absorbance"),

    # U4
    ("netionic", "reactions", "hard", "Net ionic equations start from a balanced equation"),
    ("particulate", "reactions", "soft", "Particle diagrams represent the same equation"),
    ("change", "reactions", "soft", "A chemical change is an equation's story"),
    ("rxtypes", "netionic", "hard", "Redox and precipitation are read off the ionic equation"),

    # U5
    ("ratelaw", "rate", "hard", "A rate law is fitted to measured rates"),
    ("collision", "rate", "hard", "Collision reasoning explains the measured rate"),
    ("elementary", "ratelaw", "hard", "Elementary steps carry their own rate laws"),
    ("mechanism", "elementary", "hard", "A mechanism is a sequence of elementary steps"),
    ("catalysis", "collision", "hard", "A catalyst works on the collision barrier"),

    # U6
    ("heat", "enthalpy-sign", "soft", "Heat flow explains the observed sign"),
    ("calorimetry", "heat", "hard", "Calorimetry measures the heat exchanged"),
    ("phaseenergy", "heat", "soft", "Latent heat is heat with no temperature change"),
    ("enthalpy", "calorimetry", "hard", "Reaction enthalpies come from calorimetry"),
    ("hess", "enthalpy", "hard", "Hess's law combines known reaction enthalpies"),

    # U7
    ("qk", "equil", "hard", "Q compares a composition with the equilibrium state"),
    ("equilpart", "equil", "soft", "Particle pictures show the equilibrium mixture"),
    ("kcalc", "qk", "hard", "K calculations need the equilibrium expression"),
    ("lechat", "qk", "hard", "A shift is a move of Q relative to K"),
    ("ksp", "kcalc", "soft", "Ksp is a K with a solubility meaning"),

    # U8
    ("phpoh", "bronsted", "hard", "pH quantifies the proton transfer already named"),
    ("ka", "phpoh", "hard", "Weak-acid pH needs Ka rather than the strong-acid shortcut"),
    ("buffers", "ka", "hard", "Buffer reasoning needs the Ka equilibrium"),
    ("titration", "ka", "hard", "Titration curves are weak-acid equilibria traced out"),
    ("acidstructure", "bronsted", "soft", "Strength is a property of the conjugate pair"),
    ("acidstructure", "vsepr", "soft", "Conjugate-base stability is read from structure"),

    # U9
    ("kineticcontrol", "gibbs", "hard", "Kinetic control is defined against the thermodynamic outcome"),
    ("kineticcontrol", "ratelaw", "soft", "Timescales come from the rate law"),
    ("galvanic", "rxtypes", "hard", "A cell is a separated redox reaction"),
    ("galvanic", "gibbs", "soft", "Cell potential is a free-energy statement"),
    ("electrolysis", "galvanic", "hard", "Electrolysis is the same cell driven backwards"),
    ("faraday", "electrolysis", "hard", "Quantitative electrolysis needs the electrode reaction"),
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
            "standards": ["ap-chemistry:" + c for c in codes],
            "ageRangeStart": a0, "ageRangeEnd": a1,
        })
    deps = [{"topicId": PREFIX + t, "prerequisiteId": p if p.startswith("mt_") else PREFIX + p,
             "strength": s, "reason": r} for t, p, s, r in EDGES]

    tp = {"version": "hs-v1",
          "note": "Chemistry（Grade 9-12）扩展层，subject 沿用上游的 Science；锚点用 AP Chemistry（U1-U9）"
                  "的单元编号，池在 data/marble_hs/standards_precollege_science.json。id 前缀 mtx_chm_。"
                  "生成 scripts/author_marble_hs_chemistry.py。",
          "base": {"repo": "https://github.com/withmarbleapp/os-taxonomy", "file": "data/topics.json",
                   "sha256": BASE_SHA, "topicCount": 1810, "edgeCount": 3796},
          "topicCount": len(topics), "topics": topics}
    dp = {"version": "hs-v1",
          "note": "Chemistry 扩展层先修边；指向 mt_ 的边是接缝。",
          "baseSha256": BASE_SHA, "edgeCount": len(deps), "dependencies": deps}
    os.makedirs(OUT, exist_ok=True)
    for payload, name in ((tp, "topics_hs_chemistry.json"), (dp, "dependencies_hs_chemistry.json")):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print("Chemistry topics %d edges %d" % (len(topics), len(deps)))


if __name__ == "__main__":
    main()
