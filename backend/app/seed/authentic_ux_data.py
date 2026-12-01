# ===== Yeh file kya karti hai =====
# UI/UX design ke "authentic" questions. Har question ka answer ek public, authoritative source me likha hai
# (W3C WCAG, Nielsen Norman Group, Design Council, Laws of UX, MeasuringU, Brad Frost) - wahi source_url banta hai
# aur answer_check = "published_source" (student ko "Matches published source" + source link dikhta hai).
# Har URL aur har answer 2026-12-01 ko source page khol ke check kiya gaya.
# Wording HAMARI apni hai (original), kisi source ka text copy nahi kiya.
#
# Format: (company, topic, difficulty, source_title, source_url, question_text, [CORRECT, wrong, wrong, wrong],
#          explanation). Pehla option hamesha sahi; seed ke time stable shuffle hota hai.

"""Source-checked UI/UX design questions (answers verified against the cited public source)."""

W3C_CONTRAST = ("Understanding Success Criterion 1.4.3: Contrast (Minimum) - W3C WAI",
                "https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html")
W3C_COLOR = ("Understanding Success Criterion 1.4.1: Use of Color - W3C WAI",
             "https://www.w3.org/WAI/WCAG21/Understanding/use-of-color.html")
W3C_TARGET = ("Understanding Success Criterion 2.5.5: Target Size - W3C WAI",
              "https://www.w3.org/WAI/WCAG21/Understanding/target-size.html")
NNG_HEURISTICS = ("10 Usability Heuristics for User Interface Design - Nielsen Norman Group",
                  "https://www.nngroup.com/articles/ten-usability-heuristics/")
NNG_FIVE_USERS = ("Why You Only Need to Test with 5 Users - Nielsen Norman Group",
                  "https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/")
NNG_CARD_SORT = ("Card Sorting - Nielsen Norman Group", "https://www.nngroup.com/articles/card-sorting-definition/")
NNG_TREE = ("Tree Testing - Nielsen Norman Group", "https://www.nngroup.com/articles/tree-testing/")
NNG_DISCLOSURE = ("Progressive Disclosure - Nielsen Norman Group",
                  "https://www.nngroup.com/articles/progressive-disclosure/")
NNG_EMPATHY = ("Empathy Mapping - Nielsen Norman Group", "https://www.nngroup.com/articles/empathy-mapping/")
NNG_PERSONA = ("Personas Make Users Memorable - Nielsen Norman Group", "https://www.nngroup.com/articles/persona/")
DOUBLE_DIAMOND = ("The Double Diamond - Design Council",
                  "https://www.designcouncil.org.uk/our-resources/the-double-diamond/")
ATOMIC = ("Atomic Design Methodology - Brad Frost", "https://atomicdesign.bradfrost.com/chapter-2/")
FITTS = ("Fitts's Law - Laws of UX", "https://lawsofux.com/fittss-law/")
HICK = ("Hick's Law - Laws of UX", "https://lawsofux.com/hicks-law/")
JAKOB = ("Jakob's Law - Laws of UX", "https://lawsofux.com/jakobs-law/")
SUS = ("Measuring Usability with the System Usability Scale (SUS) - MeasuringU", "https://measuringu.com/sus/")

AUTHENTIC_UX = [
    ("google", "Accessibility", "medium", *W3C_CONTRAST,
     "A product team wants body text that meets WCAG 2.1 level AA. What minimum contrast ratio must normal-size "
     "text have against its background?",
     ["4.5:1", "3:1", "7:1", "2.5:1"],
     "WCAG 2.1 success criterion 1.4.3 (level AA) asks for at least 4.5:1 for normal text. Large text "
     "(18 pt, or 14 pt bold) may use 3:1, and 7:1 belongs to the stricter AAA criterion."),
    ("microsoft", "Accessibility", "medium", *W3C_CONTRAST,
     "Under WCAG 2.1 level AA, a large heading (at least 18 pt regular) needs which minimum contrast ratio?",
     ["3:1", "4.5:1", "7:1", "1.5:1"],
     "Success criterion 1.4.3 relaxes the requirement for large-scale text to 3:1, because bigger letters stay "
     "readable at lower contrast. Normal text still needs 4.5:1."),
    ("amazon", "Accessibility", "easy", *W3C_COLOR,
     "A checkout form marks required fields only by printing their labels in red. Which WCAG success criterion "
     "does this break?",
     ["1.4.1 Use of Color", "1.4.3 Contrast (Minimum)", "2.4.4 Link Purpose", "1.1.1 Non-text Content"],
     "Success criterion 1.4.1 says colour must not be the only visual means of conveying information. Add a "
     "text marker such as '(required)' or an icon so people who cannot tell the colours apart still get it."),
    ("google", "Accessibility", "hard", *W3C_TARGET,
     "WCAG 2.1 success criterion 2.5.5 (Target Size, level AAA) asks pointer targets to be at least how large?",
     ["44 by 44 CSS pixels", "24 by 24 CSS pixels", "32 by 32 CSS pixels", "64 by 64 CSS pixels"],
     "Criterion 2.5.5 sets 44 by 44 CSS pixels for pointer targets, with exceptions such as inline links or an "
     "equivalent larger control on the same page. Bigger targets help people with limited dexterity."),
    ("microsoft", "Usability principles", "easy", *NNG_HEURISTICS,
     "A progress bar that shows how much of a file upload is complete applies which of Nielsen's 10 usability "
     "heuristics?",
     ["Visibility of system status", "Error prevention", "Aesthetic and minimalist design",
      "Help and documentation"],
     "Heuristic 1, visibility of system status: the design should keep users informed about what is going on "
     "through timely feedback, such as a progress indicator."),
    ("amazon", "Usability principles", "medium", *NNG_HEURISTICS,
     "Showing recently searched items in a search box, so users don't have to remember and retype them, applies "
     "which of Nielsen's usability heuristics?",
     ["Recognition rather than recall", "User control and freedom", "Consistency and standards",
      "Flexibility and efficiency of use"],
     "Heuristic 6, recognition rather than recall: reduce memory load by making options and information visible, "
     "so users recognise them instead of recalling them."),
    ("google", "User research", "medium", *NNG_FIVE_USERS,
     "Nielsen Norman Group's research on qualitative usability testing recommends which approach for a limited "
     "budget?",
     ["Several small tests of about 5 users each, iterating on the design between them",
      "One large test with 50 users at the end of the project",
      "Testing only with internal team members",
      "Skipping testing until the product launches"],
     "NN/g reports that a first test with 5 users finds about 85% of usability problems, so it is better to run "
     "several small studies and fix the design in between than one big study."),
    ("microsoft", "Information architecture", "easy", *NNG_CARD_SORT,
     "In which research method do participants group labelled topics into categories that make sense to them, to "
     "inform a site's information architecture?",
     ["Card sorting", "Tree testing", "A/B testing", "Eye tracking"],
     "In card sorting, participants organise topic cards into groups. Their groupings reveal users' mental "
     "models and guide how navigation and content should be structured."),
    ("amazon", "Information architecture", "medium", *NNG_TREE,
     "A team wants to check whether users can find items in a proposed menu structure before any visual design "
     "exists. Which method fits best?",
     ["Tree testing", "Card sorting", "Heatmap analysis", "Five-second test"],
     "Tree testing gives participants a text-only version of the category hierarchy and asks them to find "
     "items, so it measures findability of the structure itself, without visual design."),
    ("google", "Interaction design", "easy", *NNG_DISCLOSURE,
     "Hiding advanced, rarely used settings behind an 'Advanced options' link, so the main screen shows only the "
     "essentials, is called what?",
     ["Progressive disclosure", "Skeuomorphism", "Gamification", "Information scent"],
     "Progressive disclosure defers advanced or rarely used features to a secondary screen. This keeps the "
     "interface easier to learn and less error-prone."),
    ("microsoft", "User research", "easy", *NNG_EMPATHY,
     "What are the four quadrants of a traditional empathy map?",
     ["Says, Thinks, Does, Feels", "Goals, Tasks, Pains, Gains", "Who, What, Where, Why",
      "Plan, Do, Check, Act"],
     "A traditional empathy map has four quadrants: what the user says, thinks, does and feels. Teams sometimes "
     "add extra areas such as goals."),
    ("amazon", "User research", "easy", *NNG_PERSONA,
     "According to Nielsen Norman Group, what is a persona in UX design?",
     ["A fictional but realistic description of a typical or target user, based on user research",
      "A real customer's account profile", "The product owner's description of themselves",
      "A marketing slogan for the product"],
     "A persona is a fictional yet realistic description of a typical or target user. It must be built from "
     "real user research, otherwise it only reflects the team's assumptions."),
    ("google", "Design process", "medium", *DOUBLE_DIAMOND,
     "What are the four phases of the Design Council's Double Diamond?",
     ["Discover, Define, Develop, Deliver", "Research, Sketch, Build, Launch", "Empathise, Ideate, Code, Ship",
      "Plan, Prototype, Test, Release"],
     "The Double Diamond moves through Discover and Define (exploring then narrowing the problem) and then "
     "Develop and Deliver (exploring then narrowing the solution)."),
    ("microsoft", "Design systems", "medium", *ATOMIC,
     "In Brad Frost's Atomic Design, a search form made of a label, a text input and a button is an example of "
     "which level?",
     ["Molecule", "Atom", "Organism", "Template"],
     "Atomic Design has five levels: atoms, molecules, organisms, templates and pages. The label, input and "
     "button are atoms; combined into a working search form they form a molecule."),
    ("amazon", "Usability principles", "easy", *FITTS,
     "Fitts's law says the time to acquire a target (for example, to click a button) depends on what?",
     ["The distance to the target and the size of the target", "The colour and label of the target",
      "The number of options on the screen", "The user's typing speed"],
     "Fitts's law: the time to acquire a target is a function of its distance and size. Important actions "
     "should be large and close to where the user's pointer or thumb already is."),
    ("google", "Usability principles", "easy", *HICK,
     "Hick's law says that the time it takes to make a decision increases with what?",
     ["The number and complexity of choices", "The size of the buttons", "The page load time",
      "The screen resolution"],
     "Hick's law: decision time grows with the number and complexity of choices, so designers group, prioritise "
     "or progressively reveal options."),
    ("microsoft", "Usability principles", "medium", *JAKOB,
     "Jakob's law gives which reason for following common design conventions?",
     ["Users spend most of their time on other sites, so they expect yours to work the same way",
      "Search engines rank conventional sites higher", "Conventional layouts load faster",
      "Conventions are required by accessibility law"],
     "Jakob's law: users spend most of their time on other sites and prefer yours to work like the sites they "
     "already know, so familiar patterns reduce the effort of learning your product."),
    ("amazon", "User research", "hard", *SUS,
     "What is the System Usability Scale (SUS)?",
     ["A 10-item questionnaire whose score ranges from 0 to 100, with about 68 as the average",
      "A 5-item checklist scored from 1 to 5", "An automated accessibility checker",
      "A page-speed score from 0 to 100"],
     "SUS is a 10-item questionnaire with five response options. Responses convert to a 0-100 score, and "
     "MeasuringU reports an average of about 68 across studies."),
]
