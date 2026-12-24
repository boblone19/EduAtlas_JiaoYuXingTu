# -*- coding: utf-8 -*-
"""Marble 高中扩展层 · Computing（Grade 9-12）账本。

锚点用 AP CSA（U1-U10，29 码）+ AP CSP（U1-U5，15 码），池在
data/marble_hs/standards_precollege_science.json。Marble 上游计算课标最深 13 岁
（UK Computing 到 KS3、ACARA Digital Technologies 到 6 年级、cbse-ctai 只到 Class V），
高中段无码可挂（D-359 实测）。

domain 全部复用上游计算的 7 个域；不新增域——`Algorithms & Programming`、
`Data Representation`、`Digital Systems`、`Privacy & Security` 已经装得下高中内容。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "data", "marble_hs")
BASE_SHA = "f81676d305ecdaaff44e958747dc454c225debd431ecfd6a56c88ba0e12cf63e"
PREFIX = "mtx_cs_"

# CSP 的 15 个码与 CSA 的码在编号上撞（都有 U1-U5），只能按条目名区分。
CSP_CODES = {"U1/collaboration", "U1/program-design", "U2/binary-representation", "U2/data-compression",
             "U2/data-analysis", "U3/abstractions", "U3/control-flow", "U3/algorithms", "U3/simulation",
             "U4/hardware", "U4/networks", "U4/security", "U5/digital-divide", "U5/legal-ethical",
             "U5/responsible-computing"}

AP = "Algorithms & Programming"
DR = "Data Representation"
DS = "Digital Systems"
PS = "Privacy & Security"
DD = "Designing Digital Solutions"
DT = "Digital Tools & Collaboration"

TOPICS = [
    # ---------------- CSA U1 基本类型 ----------------
    ("variables", "PROCEDURAL", AP, "Variables, Types and Assignment", 14, 15, ["U1/variables-types", "U1/output"],
     "Declare variables of primitive types, assign and update them, and trace a short program's output line by line without running it.",
     ["Trace the value of a variable through three assignments",
      "Predict the printed output of a five-line program"],
     "Can {{name}} trace a program's variables and predict its output?"),
    ("arithmetic", "PROCEDURAL", AP, "Arithmetic, Integer Division and Casting", 14, 15, ["U1/arithmetic"],
     "Evaluate arithmetic expressions with the correct precedence, explain integer division and remainder, and cast between numeric types deliberately.",
     ["Compute 7 / 2 and 7 % 2 in an int context",
      "Explain what a cast changes and what it loses"],
     "Can {{name}} evaluate an expression and say exactly what the types do to it?"),

    # ---------------- CSA U2 对象 ----------------
    ("objects", "PROCEDURAL", AP, "Objects, Methods and Parameters", 15, 16, ["U2/objects-methods"],
     "Create objects, call methods with arguments, and explain the difference between a value parameter and an object reference.",
     ["Trace a method call that returns a value",
      "Explain why changing an object in a method is visible to the caller"],
     "Can {{name}} follow an object through method calls and say what changed?"),
    ("strings", "PROCEDURAL", AP, "String Methods and Immutability", 15, 16, ["U2/string-methods"],
     "Use substring, indexOf, length and concatenation correctly, count indices from zero, and explain why a String method never changes its receiver.",
     ["Find the index of a character and take a substring around it",
      "Explain why s.toUpperCase() alone changes nothing"],
     "Can {{name}} manipulate a string with correct indices and explain immutability?"),
    ("mathmethods", "PROCEDURAL", AP, "Math Methods and Random Values", 15, 16, ["U2/wrapper-math"],
     "Use Math methods and random numbers correctly, and scale a random double into a required integer range without off-by-one errors.",
     ["Turn Math.random() into a die roll",
      "Explain why the upper bound of a random range is exclusive"],
     "Can {{name}} produce a random integer in a stated range and defend the bounds?"),

    # ---------------- CSA U3 逻辑 ----------------
    ("boolean", "CONCEPTUAL", AP, "Boolean Expressions and Operator Precedence", 14, 15, ["U3/boolean-logic"],
     "Build boolean expressions with comparison, and, or and not, apply precedence and short-circuit evaluation, and avoid the classic negation mistakes.",
     ["Evaluate a compound condition with mixed operators",
      "Explain when the right side of && is never evaluated"],
     "Can {{name}} evaluate a compound condition exactly as the machine would?"),
    ("ifelse", "PROCEDURAL", AP, "if, else if and Nested Selection", 14, 15, ["U3/if-else"],
     "Write selection statements that cover every case, order conditions so that overlapping tests behave as intended, and trace which branch runs.",
     ["Write a grading rule with four bands",
      "Explain why the order of else-if branches matters"],
     "Can {{name}} write a branch structure and prove which branch a given input takes?"),
    ("equivalent", "CONCEPTUAL", AP, "Equivalent Boolean Expressions and De Morgan", 15, 16, ["U3/equivalent-logic"],
     "Recognise when two boolean expressions are equivalent, apply De Morgan's laws, and simplify a condition without changing its truth table.",
     ["Apply De Morgan to a negated conjunction",
      "Show two expressions agree on all four input combinations"],
     "Can {{name}} prove two conditions equivalent rather than guess?"),

    # ---------------- CSA U4 循环 ----------------
    ("whileloop", "PROCEDURAL", AP, "while Loops and Loop Invariants", 15, 16, ["U4/while-loops"],
     "Write a while loop with a clear termination condition, identify its state variables, and explain why a loop that looks right may never end.",
     ["Write a loop that reads until a sentinel value",
      "Find the off-by-one that makes a loop run once too often"],
     "Can {{name}} state the loop's invariant and show that it terminates?"),
    ("forloop", "PROCEDURAL", AP, "for Loops and Traversal Patterns", 15, 16, ["U4/for-loops"],
     "Write counted loops, choose the correct bounds, and use the standard traversal, accumulation and counting patterns.",
     ["Sum the even numbers below a limit",
      "Explain why the bound is exclusive in a standard for loop"],
     "Can {{name}} pick the right loop bounds and pattern for the task?"),
    ("nestedloop", "PROCEDURAL", AP, "Nested Loops and Runtime Growth", 16, 17, ["U4/nested-loops"],
     "Trace nested loops, compute the number of iterations, and explain how nesting changes the growth of running time.",
     ["Count the iterations of a double loop",
      "Explain why a nested loop over n is quadratic"],
     "Can {{name}} count the work a nested loop does?"),

    # ---------------- CSA U5 类 ----------------
    ("classdesign", "PROCEDURAL", AP, "Designing a Class", 16, 17, ["U5/class-design"],
     "Design a class with private instance variables, a constructor that initialises them, and methods that keep the object consistent.",
     ["Write a class with two fields and a constructor",
      "Explain why fields are private"],
     "Can {{name}} design a class whose state cannot be broken from outside?"),
    ("accessors", "PROCEDURAL", AP, "Accessors, Mutators and Encapsulation", 16, 17, ["U5/accessors-mutators"],
     "Write accessors and mutators, decide when a mutator must validate, and explain what encapsulation protects.",
     ["Write a setter that rejects an invalid value",
      "Explain why returning a mutable field directly is a leak"],
     "Can {{name}} write accessors and mutators that preserve the invariant?"),
    ("static", "CONCEPTUAL", AP, "Static Members and Class State", 16, 17, ["U5/static"],
     "Explain the difference between static and instance members, decide which a design needs, and predict the effect of shared state.",
     ["Explain why a counter shared by all instances must be static",
      "Explain why a static method cannot use this"],
     "Can {{name}} say which members belong to the class and which to the object?"),
    ("references", "CONCEPTUAL", AP, "References, Aliasing and Null", 16, 17, ["U5/references"],
     "Explain that an object variable holds a reference, trace aliasing when two variables name one object, and handle null safely.",
     ["Predict what happens when two references are assigned",
      "Explain why a null check comes before a method call"],
     "Can {{name}} trace aliasing and avoid the null trap?"),

    # ---------------- CSA U6 数组 ----------------
    ("arrays", "PROCEDURAL", DR, "Arrays: Declaration, Traversal and Bounds", 16, 17, ["U6/array-basics"],
     "Declare and initialise arrays, traverse them with correct bounds, and explain why the last valid index is length minus one.",
     ["Sum an int array",
      "Explain the error at index length"],
     "Can {{name}} traverse an array without stepping outside it?"),
    ("arrayalgo", "PROCEDURAL", DR, "Standard Array Algorithms", 16, 17, ["U6/array-algorithms"],
     "Write the standard array algorithms — sum, average, minimum, maximum, linear search — and combine them in one pass when possible.",
     ["Find the maximum and its index in one pass",
      "Explain when two passes are genuinely needed"],
     "Can {{name}} choose between one-pass and multi-pass and justify it?"),
    ("arraymutation", "PROCEDURAL", DR, "Mutating Arrays and Shift Algorithms", 16, 17, ["U6/array-mutation"],
     "Insert and remove elements by shifting, and explain why mutating while traversing can skip or duplicate elements.",
     ["Remove an element and close the gap",
      "Explain what goes wrong when you shift while iterating forward"],
     "Can {{name}} shift correctly and say why traversal order matters?"),

    # ---------------- CSA U7 ArrayList ----------------
    ("arraylist", "PROCEDURAL", DR, "ArrayList Basics and Autoboxing", 16, 17, ["U7/arraylist-basics"],
     "Use an ArrayList's add, get, set and size correctly, explain autoboxing, and choose between an array and a list.",
     ["Build a list and read an element",
      "Explain why size() is called with parentheses and length is not"],
     "Can {{name}} use a list correctly and justify the choice over an array?"),
    ("arraylistremove", "PROCEDURAL", DR, "Removing from a List Without Skipping", 17, 18, ["U7/arraylist-remove"],
     "Remove elements from a list while traversing it, and explain why the index must not advance after a removal.",
     ["Write a removal loop that deletes all matching elements",
      "Explain the skip bug when the index advances anyway"],
     "Can {{name}} remove in a loop without skipping?"),
    ("arraylistalgo", "PROCEDURAL", DR, "List Algorithms and Enhanced for Limits", 17, 18, ["U7/arraylist-algorithms"],
     "Apply the standard algorithms to lists, and explain what the enhanced for loop cannot do when elements must be removed.",
     ["Use an enhanced for to compute an average",
      "Explain why removal inside an enhanced for fails"],
     "Can {{name}} pick the loop form the algorithm actually needs?"),

    # ---------------- CSA U8 二维数组 ----------------
    ("grid", "PROCEDURAL", DR, "2D Arrays and Row-Major Traversal", 17, 18, ["U8/2d-traversal"],
     "Declare a rectangular 2D array, traverse it row by row and column by column, and keep row and column indices straight.",
     ["Print a grid row by row",
      "Explain the difference between length and length of a row"],
     "Can {{name}} traverse a grid in either direction without swapping indices?"),
    ("gridalgo", "PROCEDURAL", DR, "Grid Algorithms and Neighbour Checks", 17, 18, ["U8/2d-algorithms"],
     "Write grid algorithms — row sums, search, neighbour checks — and guard the edges so that no index leaves the array.",
     ["Sum each row of a grid",
      "Write a neighbour check that stays in bounds at a corner"],
     "Can {{name}} write a grid algorithm that survives the edges?"),

    # ---------------- CSA U9 继承 ----------------
    ("inheritance", "CONCEPTUAL", AP, "Inheritance and the super Call", 17, 18, ["U9/inheritance"],
     "Extend a class, call the parent constructor with super, override methods deliberately, and explain what a subclass inherits and what it does not.",
     ["Write a subclass that adds one field",
      "Explain why the parent constructor runs first"],
     "Can {{name}} extend a class and say exactly what is inherited?"),
    ("polymorphism", "CONCEPTUAL", AP, "Polymorphism and Dynamic Dispatch", 17, 18, ["U9/polymorphism"],
     "Explain why a parent-typed reference can hold a subclass object, which method actually runs, and how that enables generic code.",
     ["Predict which override runs for a parent-typed reference",
      "Explain why the declared type and the actual type differ in effect"],
     "Can {{name}} predict the method actually called and explain why?"),
    ("abstract", "CONCEPTUAL", AP, "Abstract Classes and Interfaces", 17, 18, ["U9/abstract-interfaces"],
     "Decide between an abstract class and an interface, write both, and explain what a class promises by implementing one.",
     ["Turn a shared base into an abstract class",
      "Explain when an interface is the better contract"],
     "Can {{name}} choose the right contract type and justify it?"),

    # ---------------- CSA U10 递归 ----------------
    ("recursion", "PROCEDURAL", AP, "Recursive Methods and Base Cases", 17, 18, ["U10/recursive-methods"],
     "Write a recursive method with an explicit base case, trace its call stack, and explain why a missing base case overflows the stack.",
     ["Write a recursive sum of a range",
      "Trace the call stack three levels deep"],
     "Can {{name}} write recursion and trace the stack it builds?"),
    ("searchsort", "PROCEDURAL", AP, "Recursive Search and Merge Sort", 17, 18, ["U10/recursive-search-sort"],
     "Implement binary search and merge sort recursively, state why each needs sorted input, and compare their growth with linear search and selection sort.",
     ["Binary search a sorted array and count the steps",
      "Explain why merge sort is n log n"],
     "Can {{name}} implement and compare the recursive algorithms on cost?"),

    # ---------------- CSP U1 创造性开发 ----------------
    ("collaboration", "CONCEPTUAL", DT, "Collaborative Development and Versioning", 14, 15, ["U1/collaboration"],
     "Describe how a team splits work on a program, why version control exists, and what makes a merge conflict happen.",
     ["Explain what a commit records",
      "Describe how two people editing one file create a conflict"],
     "Can {{name}} describe a team workflow and where it breaks?"),
    ("programdesign", "PROCEDURAL", DD, "Program Design, Inputs and Outputs", 15, 16, ["U1/program-design"],
     "Turn a problem statement into a program plan with defined inputs, outputs and processing steps before any code is written.",
     ["Write the input-process-output plan for a quiz app",
      "Explain why planning first reduces rework"],
     "Can {{name}} turn a requirement into an input-process-output plan?"),

    # ---------------- CSP U2 数据 ----------------
    ("binary", "CONCEPTUAL", DR, "Binary Representation of Data", 14, 15, ["U2/binary-representation"],
     "Convert between binary and decimal, explain how text, images and sound are encoded as numbers, and why bit depth sets precision.",
     ["Convert 1011 to decimal and back",
      "Explain how a pixel colour becomes a number"],
     "Can {{name}} convert and explain what a bit pattern stands for?"),
    ("compression", "CONCEPTUAL", DR, "Lossless and Lossy Compression", 15, 16, ["U2/data-compression"],
     "Distinguish lossless from lossy compression, explain the trade-off each makes, and choose one for a stated purpose.",
     ["Choose a format for a legal document and justify it",
      "Explain what is lost when an image is compressed lossily"],
     "Can {{name}} pick a compression and name what it costs?"),
    ("dataanalysis", "PROCEDURAL", DR, "Data Analysis, Cleaning and Visualisation", 16, 17, ["U2/data-analysis"],
     "Clean a dataset, compute summary statistics, choose a chart that answers the question, and state what the data cannot show.",
     ["Find an outlier and decide whether to drop it",
      "Choose the chart that shows a distribution honestly"],
     "Can {{name}} clean, summarise and read a dataset without overclaiming?"),

    # ---------------- CSP U3 算法与编程 ----------------
    ("abstraction", "CONCEPTUAL", AP, "Abstraction and Procedural Decomposition", 15, 16, ["U3/abstractions"],
     "Break a problem into named procedures, hide detail behind a clear interface, and explain why abstraction makes a program easier to change.",
     ["Split a program into three named procedures",
      "Explain what a caller needs to know about a procedure"],
     "Can {{name}} decompose a problem and defend the boundaries?"),
    ("controlflow", "CONCEPTUAL", AP, "Sequential, Selection and Iterative Control", 15, 16, ["U3/control-flow"],
     "Combine sequence, selection and iteration to express an algorithm, and read a flowchart or pseudocode into the same structure.",
     ["Turn a flowchart into pseudocode",
      "Explain which construct a repeated check needs"],
     "Can {{name}} read control flow from a diagram and reproduce it in code?"),
    ("algorithms", "PROCEDURAL", AP, "Algorithm Design and Efficiency", 16, 17, ["U3/algorithms"],
     "Design an algorithm for a stated task, compare two solutions by the work they do, and explain why the same output can cost very differently.",
     ["Compare linear and binary search step counts",
      "Explain why a nested loop solution is slower on large input"],
     "Can {{name}} compare two algorithms by cost, not by preference?"),
    ("simulation", "CONCEPTUAL", AP, "Simulation and Modelling", 16, 17, ["U3/simulation"],
     "Explain how a simulation models a system with rules and random variation, and state what a simulation can and cannot predict.",
     ["Describe the rules a traffic simulation needs",
      "Explain why one run of a random simulation proves little"],
     "Can {{name}} describe a model's rules and its limits?"),

    # ---------------- CSP U4 系统与网络 ----------------
    ("hardware", "CONCEPTUAL", DS, "Hardware, Software and the Fetch-Execute Cycle", 14, 15, ["U4/hardware"],
     "Describe the roles of processor, memory and storage, and trace one instruction through fetch, decode and execute.",
     ["Explain the difference between memory and storage",
      "Trace one instruction through the cycle"],
     "Can {{name}} explain what the machine does with one instruction?"),
    ("networks", "CONCEPTUAL", DS, "Networks, Packets and the Internet", 15, 16, ["U4/networks"],
     "Explain how data is split into packets, addressed and reassembled, and why the internet is described as a network of networks.",
     ["Explain why a message is split into packets",
      "Describe what an IP address identifies"],
     "Can {{name}} explain how a message reaches a host it has never met?"),
    ("security", "CONCEPTUAL", PS, "Network Security, Encryption and Authentication", 16, 17, ["U4/security"],
     "Explain symmetric and public-key encryption at the level of what each solves, and describe how authentication and certificates stop impersonation.",
     ["Explain what a public key can and cannot do",
      "Explain how a certificate prevents a fake site"],
     "Can {{name}} explain what encryption protects and what it does not?"),

    # ---------------- CSP U5 计算的影响 ----------------
    ("digitaldivide", "CONCEPTUAL", DT, "The Digital Divide and Access", 17, 18, ["U5/digital-divide"],
     "Explain the digital divide in terms of access, skills and affordability, and identify who is excluded by a design decision.",
     ["Name three layers of the divide",
      "Identify who a mobile-only design excludes"],
     "Can {{name}} name who is left out and why?"),
    ("legal", "CONCEPTUAL", PS, "Legal and Ethical Use of Data", 17, 18, ["U5/legal-ethical"],
     "Distinguish legal from ethical, apply consent and data-minimisation principles, and recognise when a permitted use is still harmful.",
     ["Explain why consent alone does not make a use ethical",
      "Name what data minimisation would remove from a form"],
     "Can {{name}} separate what is allowed from what is right?"),
    ("responsible", "CONCEPTUAL", PS, "Responsible Computing and Its Impacts", 17, 18, ["U5/responsible-computing"],
     "Evaluate a computing system's benefits and harms across stakeholders, including bias, energy cost and effect on work.",
     ["List stakeholders affected by a recommendation system",
      "Weigh the benefit and harm of automating a decision"],
     "Can {{name}} argue a system's impact from more than one stakeholder's view?"),
]

EDGES = [
    # 接缝
    ("variables", "mt_YZOjP8KHsM", "hard", "Variables in programs is the base topic itself"),
        ("ifelse", "mt_nfGAtwqSvP", "hard", "Decisions and input in programs is the base topic"),
    ("boolean", "mt_iqmt8wL26h", "soft", "Decisions and repeats is the base of conditions"),
    ("whileloop", "mt_6XbAmdmjDb", "hard", "Loops in programs is the base topic"),
    ("nestedloop", "mt_JTuhd-cPiV", "hard", "Nested loops in code is the base topic"),
    ("arrays", "mt_YZOjP8KHsM", "soft", "Variables in programs is where holding many values starts"),
    ("collaboration", "mt_JI0Iv01hCT", "hard", "Collaborating in shared documents is the base topic"),
    ("programdesign", "mt_5CcwPYEafI", "hard", "Writing user stories is the base of planning a program"),
    ("binary", "mt_WQiVj8gIRs", "hard", "Binary on and off is the base topic"),
    ("compression", "mt_sHMpam8zcd", "hard", "All data as numbers is the base of encoding"),
    ("dataanalysis", "mt_sHMpam8zcd", "soft", "Numbers as data is where analysis begins"),
    ("hardware", "mt_GKL5Usnd11", "hard", "Inside a computer is the base topic"),
    ("networks", "mt_Hft-0nxZvB", "hard", "Computer networks is the base topic"),
    ("security", "mt_pWaBywSX9V", "hard", "A different password per account is the base of authentication"),
    ("digitaldivide", "mt_MXxVMCr7_4", "soft", "Community impact of digital solutions is where exclusion appears"),
    ("legal", "mt_0XHRJ49akv", "soft", "My digital footprint is the base of data ethics"),
    ("responsible", "mt_MXxVMCr7_4", "hard", "Community impact of digital solutions is the base of impact analysis"),

    # CSA 链
    ("arithmetic", "variables", "hard", "Arithmetic needs a variable to hold the result"),
        ("objects", "variables", "hard", "An object reference is a typed variable"),
    ("strings", "objects", "hard", "String methods are method calls on an object"),
    ("mathmethods", "arithmetic", "soft", "Math methods extend the arithmetic already met"),
    ("references", "objects", "hard", "Aliasing is a property of object references"),
    ("ifelse", "boolean", "hard", "A branch tests a boolean expression"),
    ("equivalent", "boolean", "hard", "Equivalence is a claim about boolean expressions"),
    ("forloop", "whileloop", "soft", "A for loop is a counted while loop"),
    ("nestedloop", "forloop", "hard", "Nesting needs the single loop already written"),
    ("classdesign", "objects", "hard", "Designing a class explains where objects come from"),
    ("accessors", "classdesign", "hard", "Accessors only exist once fields are private"),
    ("static", "classdesign", "soft", "Static members are a design choice inside a class"),
    ("arrayalgo", "arrays", "hard", "Array algorithms need traversal"),
    ("arraymutation", "arrays", "hard", "Shifting is mutation of the same array"),
    ("arraylist", "arrays", "hard", "A list is the growable version of an array"),
    ("arraylistremove", "arraylist", "hard", "Removal is a list operation"),
    ("arraylistalgo", "arraylist", "hard", "List algorithms need the list itself"),
    ("grid", "arrays", "hard", "A 2D array is an array of arrays"),
    ("gridalgo", "grid", "hard", "Grid algorithms need a correct traversal"),
    ("inheritance", "classdesign", "hard", "Inheritance extends a class already designed"),
    ("polymorphism", "inheritance", "hard", "Dynamic dispatch needs a subclass"),
    ("abstract", "polymorphism", "hard", "Abstract contracts are used through polymorphism"),
    ("recursion", "objects", "soft", "Recursion is a method calling methods"),
    ("searchsort", "recursion", "hard", "Both algorithms are written recursively"),

    # CSP 链
    ("programdesign", "collaboration", "soft", "Planning is what a team coordinates on"),
    ("abstraction", "programdesign", "soft", "Decomposition is the plan made concrete"),
    ("controlflow", "ifelse", "soft", "Control flow generalises selection"),
    ("algorithms", "controlflow", "hard", "An algorithm is control flow plus a terminating rule"),
    ("simulation", "algorithms", "soft", "Simulation is an algorithm run over a model"),
    ("networks", "hardware", "soft", "Networks connect the machines already described"),
    ("security", "networks", "hard", "Security is a property of a network exchange"),
    ("legal", "security", "soft", "Data protection is where security meets law"),
    ("responsible", "legal", "hard", "Impact analysis needs the legal baseline"),
    ("digitaldivide", "responsible", "soft", "Access is one dimension of impact"),
    ("compression", "binary", "hard", "Compression operates on the bit pattern"),
    ("dataanalysis", "compression", "soft", "Analysing data needs it stored sensibly"),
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
            "id": PREFIX + tid, "type": typ, "subject": "Computing", "domain": dom,
            "name": name, "description": desc,
            "centrality": round(indeg[PREFIX + tid] / (n - 1), 4),
            "evidence": ev, "assessmentPrompt": prompt,
            "standards": ["ap-cs-principles:" + c if c in CSP_CODES else "ap-cs-a:" + c for c in codes],
            "ageRangeStart": a0, "ageRangeEnd": a1,
        })
    deps = [{"topicId": PREFIX + t, "prerequisiteId": p if p.startswith("mt_") else PREFIX + p,
             "strength": s, "reason": r} for t, p, s, r in EDGES]

    tp = {"version": "hs-v1",
          "note": "Computing（Grade 9-12）扩展层；锚点用 AP CSA（U1-U10）与 AP CSP（U1-U5）的单元编号，"
                  "池在 data/marble_hs/standards_precollege_science.json。id 前缀 mtx_cs_。"
                  "生成 scripts/author_marble_hs_computing.py。",
          "base": {"repo": "https://github.com/withmarbleapp/os-taxonomy", "file": "data/topics.json",
                   "sha256": BASE_SHA, "topicCount": 1810, "edgeCount": 3796},
          "topicCount": len(topics), "topics": topics}
    dp = {"version": "hs-v1",
          "note": "Computing 扩展层先修边；指向 mt_ 的边是接缝。",
          "baseSha256": BASE_SHA, "edgeCount": len(deps), "dependencies": deps}
    os.makedirs(OUT, exist_ok=True)
    for payload, name in ((tp, "topics_hs_computing.json"), (dp, "dependencies_hs_computing.json")):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print("Computing topics %d edges %d" % (len(topics), len(deps)))


if __name__ == "__main__":
    main()
