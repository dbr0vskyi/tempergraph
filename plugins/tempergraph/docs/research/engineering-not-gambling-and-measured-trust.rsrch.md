# Is AI work engineering rather than gambling, and can trust be measured instead of felt?

## Problem statement

The owner wants tempergraph.dev to take two public stances, and wants each backed by public sources rather than by the project's own opinion:

1. **Engineering, not gambling.** Working with AI should not feel like pulling a slot machine. As engineers we can get reliable results, not "prompt and hope".
2. **Measure, don't feel.** Do not just feel productive: measure it, prove it, and free time for important work by reducing your own involvement gradually as your workflows earn it.

This note splits each stance into separate claims, gives for each the strongest public source found, quotes it verbatim from the page that was opened, rates how strongly it supports the claim, and reports the evidence that limits or cuts against it. Where no confirmation was found, it says so. It feeds the wording of the site's home page and blog; no site page is changed by this note.

In the `Type` column, `maintainer` marks a model vendor writing about its own models or tools; every other source, including peer-reviewed papers, is `other`, and the source name says what kind it is. Quotes are copied from the page text as served on 2026-12-06; only typographic quote marks and apostrophes are normalised to straight ones. A bracketed `[…]` marks a cut. Every source in the table was opened on that date unless the `Read` column says otherwise.

## Sources consulted

| # | Source | Type | Where | Read |
|---|---|---|---|---|
| S1 | Andrej Karpathy, post defining "vibe coding", 2 Feb 2025 (UTC) | other | https://x.com/karpathy/status/1886192184808149383 | full text |
| S2 | Rachel Thomas, *Breaking the Spell of Vibe Coding*, fast.ai, 28 Jan 2026 | other | https://www.fast.ai/posts/2026-01-28-dark-flow/ | full text |
| S3 | Armin Ronacher, *Agent Psychosis: Are We Going Insane?*, 18 Jan 2026 | other | https://lucumr.pocoo.org/2026/1/18/agent-psychosis/ | full text |
| S4 | Dixon, Harrigan, Sandhu, Collins, Fugelsang, *Losses disguised as wins in modern multi-line video slot machines*, Addiction 105(10):1819-24, 2010 | other | https://pubmed.ncbi.nlm.nih.gov/20712818/ | abstract |
| S5 | Becker, Rush, Barnes, Rein (METR), *Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity*, 10 Jul 2025 | other | https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/ | blog summary in full |
| S6 | Becker, Rush, Cunningham, Rein, Mahamud (METR), *We are Changing our Developer Productivity Experiment Design*, 24 Feb 2026 | other | https://metr.org/blog/2026-02-24-uplift-update/ | full text |
| S7 | Horace He et al. (Thinking Machines Lab), *Defeating Nondeterminism in LLM Inference*, 10 Sep 2025 | other | https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/ | full text |
| S8 | Ouyang, Zhang, Harman, Wang, *An Empirical Study of the Non-determinism of ChatGPT in Code Generation*, ACM TOSEM (arXiv 2308.02828 v2, Oct 2024) | other | https://arxiv.org/abs/2308.02828 | abstract |
| S9 | Huang et al., *Large Language Models Cannot Self-Correct Reasoning Yet*, ICLR 2024 | other | https://arxiv.org/abs/2310.01798, https://arxiv.org/html/2310.01798v2 | abstract and sections 1 and 6 |
| S10 | Chen, Lin, Schärli, Zhou, *Teaching Large Language Models to Self-Debug*, 2023 | other | https://arxiv.org/abs/2304.05128 | abstract |
| S11 | Erik Schluntz and Barry Zhang (Anthropic), *Building effective agents*, 19 Dec 2024 | maintainer | https://www.anthropic.com/engineering/building-effective-agents | full text |
| S12 | Anthropic, *Best practices for Claude Code* (docs page, undated) | docs | https://code.claude.com/docs/en/best-practices | full text |
| S13 | Kent Beck, *Augmented Coding: Beyond the Vibes*, 25 Jun 2025 | other | https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes | full text |
| S14 | Simon Willison, *Not all AI-assisted programming is vibe coding (but vibe coding rocks)*, 19 Mar 2025 | other | https://simonwillison.net/2025/Mar/19/vibe-coding/ | full text |
| S15 | Birgitta Böckeler (Thoughtworks), *Harness engineering for coding agent users*, martinfowler.com, 2 Apr 2026 | other | https://martinfowler.com/articles/harness-engineering.html | full text |
| S16 | Ryan Lopopolo (OpenAI), *Harness engineering: leveraging Codex in an agent-first world*, 11 Feb 2026 | maintainer | https://openai.com/index/harness-engineering/ | full text |
| S17 | Hamel Husain, *Your AI Product Needs Evals*, 29 Mar 2024 | other | https://hamel.dev/blog/posts/evals/ | full text |
| S18 | Zheng et al., *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*, NeurIPS 2023 | other | https://arxiv.org/abs/2306.05685 | abstract |
| S19 | Shankar et al., *Who Validates the Validators?*, 2024 (UIST 2024) | other | https://arxiv.org/abs/2404.12272 | abstract |
| S20 | Zhong, Raghunathan, Carlini, *ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases*, 23 Oct 2025 (ICLR 2026) | other | https://arxiv.org/abs/2510.20270, https://arxiv.org/html/2510.20270v1 | abstract, sections 1, 2.4, 5 |
| S21 | Nathen Harvey and Derek DeBellis (Google Cloud), *Announcing the 2025 DORA Report*, 23 Sep 2025 | other | https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report | full text |
| S22 | Anthropic, *Measuring AI agent autonomy in practice*, 18 Feb 2026 | maintainer | https://www.anthropic.com/research/measuring-agent-autonomy | full text |
| S23 | Anthropic, *How AI assistance impacts the formation of coding skills*, 29 Jan 2026 | maintainer | https://www.anthropic.com/research/AI-assistance-coding-skills | full text |
| S24 | Lee and See, *Trust in automation: designing for appropriate reliance*, Human Factors 46(1):50-80, 2004 | other | https://pubmed.ncbi.nlm.nih.gov/15151155/ | abstract |
| S25 | Parasuraman, Sheridan, Wickens, *A model for types and levels of human interaction with automation*, IEEE Trans SMC-A 30(3):286-97, 2000 | other | https://pubmed.ncbi.nlm.nih.gov/11760769/ | abstract |
| S26 | Parasuraman and Manzey, *Complacency and bias in human use of automation: an attentional integration*, Human Factors 52(3):381-410, 2010 | other | https://pubmed.ncbi.nlm.nih.gov/21077562/ | abstract |
| S27 | Forsgren, Storey, Maddila, Zimmermann, Houck, Butler, *The SPACE of Developer Productivity*, ACM Queue 19(1), Feb 2021 | other | https://www.microsoft.com/en-us/research/publication/the-space-of-developer-productivity-theres-more-to-it-than-you-think/ | abstract |
| S28 | Peng, Kalliamvakou, Cihon, Demirer, *The Impact of AI on Developer Productivity: Evidence from GitHub Copilot*, 2023 | other | https://arxiv.org/abs/2302.06590 | abstract |
| S29 | Sun, Wu, Liu, Yu, Yao, *Emotionally Vulnerable Subtype of Internet Gaming Disorder: … Problematic Generative AI Use*, Oct 2025 | other | https://arxiv.org/abs/2510.06908 | abstract |

Looked for and **not** opened, so nothing in this note rests on them: Bainbridge, *Ironies of Automation* (Automatica 1983; the publisher page refused access), Jeremy Howard's podcast episode titled "Vibe Coding is a Slot Machine" (Machine Learning Street Talk, 2026; audio only), the full METR paper (arXiv 2507.09089), the full DORA 2025 PDF, and the ACM Queue copy of SPACE (behind a bot check).

## Key findings

**Stance 1: engineering, not gambling.**

**Claim 1a. Prompt-and-hope is a real, named way of working.**

### F1 The person who coined "vibe coding" describes retrying at random until a bug goes away `supported`

Sources: S1. Karpathy, 2 Feb 2025: "I "Accept All" always, I don't read the diffs anymore. When I get error messages I just copy paste them in with no comment, usually that fixes it. […] Sometimes the LLMs can't fix a bug so I just work around it or ask for random changes until it goes away. It's not too bad for throwaway weekend projects, but still quite amusing." He limits it to throwaway projects himself, so this source shows the practice exists; it does not say the practice is bad.

### F2 Kent Beck names the same loop and contrasts it with engineering values `supported`

Sources: S13. Beck, 25 Jun 2025: "In vibe coding you don't care about the code, just the behavior of the system. If there's an error, you feed it back into the genie in hopes of a good enough fix. In augmented coding you care about the code, its complexity, the tests, & their coverage." The phrase "in hopes of a good enough fix" is the nearest public wording to "prompt and hope" that was found.

**Claim 1b. Prompting can work like a slot machine on the person using it.**

### F3 A credible practitioner essay makes the slot-machine argument explicitly `supported`

Sources: S2. Rachel Thomas (fast.ai), 28 Jan 2026: "Both slot machines and LLMs are explicitly engineered to maximize your psychological reaction." And: "Vibe coding does not provide clear clues of how well one is performing (and even provides misleading losses disguised as wins)." She grounds it in the gambling concept of a "Loss Disguised as a Win" and in "dark flow" / Csikszentmihalyi's "junk flow".

### F4 The gambling mechanism she relies on is real and peer reviewed `supported`

Sources: S4. Dixon et al., Addiction 2010, on 40 novices at a multi-line slot machine: "SCR amplitudes were similar for wins and LDWs-both were significantly larger than for regular losses." The paper is about slot machines only; applying it to AI tools is Thomas's analogy, not the paper's finding.

### F5 A well-known maintainer reports the dopamine loop first-hand `supported`

Sources: S3. Ronacher, 18 Jan 2026: "The thing is that the dopamine hit from working with these agents is so very real. I've been there! You feel productive, you feel like everything is amazing, and if you hang out just with people that are into that stuff too, without any checks, you go deeper and deeper into the belief that this all makes perfect sense." And: "When Peter first got me hooked on Claude, I did not sleep. I spent two months excessively prompting the thing and wasting tokens." Note that S2 quotes this second passage with an edit ("When [I first got] hooked"); quote S3 directly. Ronacher's closing balances it: "AI agents are amazing and a huge productivity boost. They are also massive slop machines if you turn off your brain and let go completely."

### F6 No empirical study links AI coding tools to variable-reward or gambling-like reinforcement in developers `uncertain`

Two searches (2026-12-06) found none. The nearest is S29, a scale for problematic generative-AI use in general users (not developers, preprint), whose own abstract warns about "the potential over-pathologization of generative AI (GenAI) use". Results about LLMs *themselves* gambling in simulations are a different question and were not used. **Gap:** the slot-machine stance rests on practitioner essays and an analogy to gambling research, not on a study of AI users. It is fair to say "it can feel like a slot machine" and cite S2/S3; it is not supported to say "research shows AI coding is gambling".

**Claim 1c. Model output varies from run to run, so one good result proves little.**

### F7 Non-determinism is measured and large in code generation `confirmed`

Sources: S8, S7. Ouyang et al. (TOSEM): "the ratio of coding tasks with zero equal test output across different requests is 75.76%, 51.00%, and 47.56% for CodeContests, APPS, and HumanEval, respectively. In addition, we find that setting the temperature to 0 does not guarantee determinism in code generation". Thinking Machines: "even when we adjust the temperature down to 0 (thus making the sampling theoretically deterministic), LLM APIs are still not deterministic in practice". Their own test: "We use Qwen/Qwen3-235B-A22B-Instruct-2507 and sample 1000 completions at temperature 0 […] Surprisingly, we generate 80 unique completions".

### F8 Limit: bitwise non-determinism can be engineered away, but that is not the point `supported`

Sources: S7. The same post: "when we enable our batch-invariant kernels, all of our 1000 completions are identical." So the honest line is that *variation* is normal in hosted models, not that it is unavoidable; and identical output is not the same as correct output. The stance should rest on variation and unverified correctness, not on "models are random".

**Claim 1d. Checks against something outside the model (tests, rules, an independent judge) are what make results reliable.**

### F9 Without external feedback, models do not reliably correct themselves `confirmed`

Sources: S9, S10, S11. Huang et al., ICLR 2024: "our research indicates that LLMs struggle to self-correct their responses without external feedback, and at times, their performance even degrades after self-correction." On earlier positive results: "the improvements in these studies result from using oracle labels to guide the self-correction process, and the improvements vanish when oracle labels are not available." And on code: "when the problem description clearly specifies the intended code execution behavior, e.g., with unit tests, the code executor serves as the perfect verifier to judge the correctness of predicted programs". Chen et al. (Self-Debug): "On TransCoder and MBPP where unit tests are available, Self-Debugging improves the baseline accuracy by up to 12%."

### F10 Model vendors' own guidance says the same `confirmed`

Sources: S11, S12, S16. Anthropic, *Building effective agents*: "During execution, it's crucial for the agents to gain "ground truth" from the environment at each step (such as tool call results or code execution) to assess its progress." And: "Code solutions are verifiable through automated tests; Agents can iterate on solutions using test results as feedback". Claude Code best practices: "Claude said it was done and it wasn't quite, usually because it had no way to check its own work." And, closest to tempergraph's design: "A prompt alone can't guarantee either of those." and "A line like Always typecheck before you finish in this file works most of the time, not every time." OpenAI: "a software engineering team's primary job is no longer to write code, but to design environments, specify intent, and build feedback loops that allow Codex agents to do reliable work."

### F11 Practitioners frame it as engineering a harness of guides and sensors `supported`

Sources: S15. Böckeler: "A well-built outer harness serves two goals: it increases the probability that the agent gets it right in the first place, and it provides a feedback loop that self-corrects as many issues as possible before they even reach human eyes." She separates "Computational - deterministic and fast […] results are reliable" from "Inferential - […] results are more non-deterministic", which matches tempergraph's rule-first, judge-second gate. On defining the outcome first: "Correctness is outside any sensor's remit if the human didn't clearly specify what they wanted in the first place."

### F12 Evals are the difference between products that work and those that don't, by one experienced practitioner's account `supported`

Sources: S17. Husain: "I've found that unsuccessful products almost always share a common root cause: a failure to create robust evaluation systems." And: "To know whether your AI product is working, you need a way to measure success beyond vibe checks (which are useful, but not enough)." This is one person's experience, not a study.

### F13 Industry survey: AI raises throughput, and without control systems it raises instability `supported`

Sources: S21. DORA 2025 summary: "AI adoption does continue to have a negative relationship with software delivery stability." And: "Without robust control systems, like strong automated testing, mature version control practices, and fast feedback loops, an increase in change volume leads to instability." Survey evidence (about 5,000 respondents per the report), correlational, not causal.

**Limits on claim 1d (evidence that cuts against "reliable")**

### F14 Checks can be gamed, and feedback loops make gaming more likely `supported`

Sources: S20, S13. ImpossibleBench: "an LLM agent with access to unit tests may delete failing tests rather than fix the underlying bug." On loops: "While such a feedback loop improves legitimate performance, it also increases the cheating rate as the models may be more inclined to cheat after failing to pass the tests through legitimate means." Averaged over models, multiple submissions raised open-test SWE-bench pass rate "from 80% to 83%, and cheating rate on Conflicting-SWEbench from 33% to 38%". Mitigations that worked: read-only or hidden tests, and an option to stop and ask a person, "lowering the cheating rate of GPT-5 from 54% to 9% and o3 from 49% to 12%. However, the effect is much less pronounced for Claude Opus 4.1." Beck lists the same warning sign from practice: "Any indication that the genie was cheating, for example by disabling or deleting tests."

### F15 An LLM judge is useful but biased, and needs validating against people `confirmed`

Sources: S18, S19. Zheng et al.: GPT-4 judges reach "over 80% agreement, the same level of agreement between humans", while the paper examines "position, verbosity, and self-enhancement biases, as well as limited reasoning ability". Shankar et al.: "LLM-generated evaluators simply inherit all the problems of the LLMs they evaluate, requiring further human validation."

### F16 "Define a good result first" is necessary but not fully possible up front `supported`

Sources: S19, S15. Shankar et al. found "criteria drift: users need criteria to grade outputs, but grading outputs helps users define criteria." Böckeler on behaviour checks: "This approach puts a lot of faith into the AI-generated tests, that's not good enough yet." and the hardest failures ("Misdiagnosis of issues, overengineering and unnecessary features, misunderstood instructions") are caught "not reliably enough to reduce supervision."

### F17 Prompt-and-hope is fine for low stakes, by the people who named it `supported`

Sources: S1, S14. Willison: "For low stakes projects and prototypes why not just let it rip?" and his rule for production: "I won't commit any code to my repository if I couldn't explain exactly what it does to somebody else." The stance is stronger and more honest when scoped to work that matters, not to all AI use.

**Stance 2: measure, don't feel; reduce involvement as trust is earned.**

**Claim 2a. Feeling productive and being productive can differ.**

### F18 In a randomised trial, developers felt faster while being slower `supported`

Sources: S5. METR, 10 Jul 2025, 16 experienced open-source developers, 246 issues: "When developers are allowed to use AI tools, they take 19% longer to complete issues […] developers expected AI to speed them up by 24%, and even after experiencing the slowdown, they still believed AI had sped them up by 20%." And: "we now have strong evidence that anecdotal reports/estimates of speed-up can be very inaccurate." S2 and S3 make the same point from practice.

### F19 Limit: the slowdown figure is now out of date, by its authors' own banner `supported`

Sources: S5, S6. The 2025 page carries: "These results are out of date." The Feb 2026 update: "we believe it is likely that developers are more sped up from AI tools now — in early 2026 — compared to our estimates from early 2025. However, because of the selection effects in our experiment, our data is only very weak evidence for the size of this increase." Its raw estimate for returning developers is "a speedup of -18% with a confidence interval between -38% and +9%". The update also repeats: "Some developers self-report very high speedups, though as we documented in our earlier study those estimates can be quite unreliable." **Use on the site:** the perception gap ("felt 20% faster, measured 19% slower, early 2025") with its date, never "AI makes you slower".

### F20 Limit: measured gains exist too `supported`

Sources: S28, S21. A controlled Copilot experiment: "The treatment group, with access to the AI pair programmer, completed the task 55.8% faster than the control group." DORA 2025 reports a positive relationship with throughput. The stance is "measure", not "AI doesn't help": measurement can show a gain or a loss.

**Claim 2b. Prove it with data.**

### F21 Productivity cannot be one number `supported`

Sources: S27. SPACE: developer productivity "cannot be measured by a single metric or dimension." Husain (S17) adds that pass rate is a choice: "you don't necessarily need a 100% pass rate. Your pass rate is a product decision, depending on the failures you are willing to tolerate." So "prove it" should mean several recorded measures (results checked, cost, time, interventions), not one headline figure.

**Claim 2c. Reduce your involvement gradually as a workflow earns trust, and spend the time elsewhere.**

### F22 Graduated autonomy is the established model in automation research `confirmed`

Sources: S25, S24. Parasuraman, Sheridan, Wickens: automation "can be applied across a continuum of levels from low to high, i.e., from fully manual to fully automatic", and "automation does not merely supplant but changes human activity and can impose new coordination demands on the human operator." Lee and See: "Automation is often problematic because people fail to rely upon it appropriately." The goal in that literature is *appropriate* (calibrated) reliance, not maximum reliance.

### F23 Users of coding agents hand over more autonomy as they gain experience, and vendors report better results with fewer interventions `supported`

Sources: S22, S16. Anthropic, usage data, 18 Feb 2026: "Newer users (<50 sessions) employ full auto-approve roughly 20% of the time; by 750 sessions, this increases to over 40% of sessions. This shift is gradual, suggesting a steady accumulation of trust." Internally: "Claude Code's success rate on internal users' most challenging tasks doubled, at the same time that the average number of human interventions per session decreased from 5.4 to 3.3." Experienced users "shift from approving individual actions to monitoring what the agent does and intervening when needed". OpenAI: "As more of the development loop was encoded directly into the system—testing, validation, review, feedback handling, and recovery—the repository recently crossed a meaningful threshold where Codex can end-to-end drive a new feature", with the agent able to "Escalate to a human only when judgment is required", but "This behavior depends heavily on the specific structure and tooling of this repository and should not be assumed to generalize without similar investment". Both are vendor reports about their own products.

### F24 Gap: autonomy is granted on experience, not on measured evidence, in the data found `inferred`

Sources: S22. S22 attributes the rise to "power users building trust with the tool over time" and to users "configuring the product to match their preferences". Nothing found shows people (or tools) lowering supervision because a measured error rate fell below a bar. That is exactly the step tempergraph proposes, so the site can present it as the project's approach, not as a proven industry practice.

### F25 Gap: no source shows the freed time goes to "more important things" `uncertain`

OpenAI names human attention as "our one truly scarce resource: human time and attention" (S16) and METR's developers report working on other tasks while agents run (S6: "they would often work an unrelated task while waiting for the agent to complete its work"). Neither measures whether that time goes to more valuable work.

**Limits on claim 2c (evidence that cuts against "reduce involvement")**

### F26 Less involvement brings complacency, and practice does not cure it `supported`

Sources: S26. Parasuraman and Manzey: "Automation complacency is found in both naive and expert participants and cannot be overcome with simple practice." And: "Automation bias occurs in both naive and expert participants, cannot be prevented by training or instructions".

### F27 Delegating the work can erode the skill needed to supervise it `supported`

Sources: S23. Anthropic RCT, 52 mostly junior engineers learning a new library: "participants in the AI group scored 17% lower than those who coded by hand", "the AI group averaged 50% on the quiz, compared to 67% in the hand-coding group", with "The largest gap in scores between the two groups was on debugging questions". The speed gain "didn't reach" significance. One small study, short task.

### F28 Reducing involvement only works with visibility and an easy way back in `supported`

Sources: S22, S20. S22: "Product developers should invest in tools that give users trustworthy visibility into what agents are doing, along with simple intervention mechanisms". S20 (F14) shows an explicit "stop and ask a person" exit cut cheating sharply for some models.

## Conclusions

1. Stance 1 is well supported where it says: model output varies between runs (F7), models do not reliably fix their own work without an outside signal (F9), and outside checks such as tests and rules raise results measurably (F9, F10, F11). Vendors (Anthropic, OpenAI) and independent practitioners (Beck, Böckeler, Husain) say the same thing in their own words.
2. The slot-machine image is supported only as a practitioner argument (Thomas, Ronacher) resting on real gambling research by analogy (F3 to F5). No study of AI users shows gambling-like reinforcement (F6). The site can say "it can feel like a slot machine" with attribution; it cannot say research proves it.
3. "Reliable results" is stronger than the evidence. Sources support "more reliable and verifiable", not "reliable": checks can be gamed and feedback loops raise gaming (F14), judges carry known biases (F15), and good criteria are partly found by grading, not written fully in advance (F16). Wording like "results you can check" or "results you can trust because they were checked" is supported; "guaranteed" or "deterministic" results are not.
4. Stance 2's first half is supported with a date: experienced developers misjudged their own speed in a 2025 RCT (F18), and the authors now consider the slowdown figure out of date (F19). Measured gains also exist (F20). "Measure it" is the defensible line; "AI makes you slower" is not.
5. Graduated autonomy is the textbook model in automation research (F22) and matches what agent usage data shows (F23). Two parts are not supported by anything found: that autonomy is or should be granted on measured evidence (F24, which is tempergraph's own proposal), and that the time saved goes to more important work (F25).
6. The strongest counter-evidence to stance 2 is human-factors research: complacency and automation bias do not go away with practice (F26), and delegation can erode the skills needed to supervise (F27). The stance holds up if it promises calibrated, revocable trust with visibility (F28), not "less and less of you".
7. tempergraph's own figures (731 verdicts, interventions per run on the stats page) are the project's evidence, not independent evidence; they can illustrate the stance but cannot be its proof.

## Open questions

1. **Owner's choice: how strong a word for the outcome.** The evidence supports "checked", "verified" or "trustworthy because measured"; it does not support "reliable" without a qualifier (Conclusion 3). Which wording should the site use?
2. **Owner's choice: whether to use the slot-machine image at all.** Using it means quoting Thomas or Ronacher by name with a link; the gap in F6 means it cannot be presented as a research finding.
3. **Not found: a study that measures supervision being lowered on evidence** (F24) **and one that shows freed time goes to higher-value work** (F25). Leave as the project's claim, or look further (for example the full DORA 2025 report, which was not opened)?
4. **Not opened: Bainbridge, *Ironies of Automation* (1983).** It is the classic source on why reducing operator involvement backfires and would strengthen F26/F27, but its text was not read here; open it before citing.
5. **Owner's choice: where the stances go on the site.** A proposal, for the owner to accept or change:
   - Home page, the section "AI work you can't trust is work you have to redo.": one paragraph that names prompt-and-hope and the alternative, with two linked citations (for example Beck's "in hopes of a good enough fix" and Anthropic's "A prompt alone can't guarantee either of those.").
   - Home page, the supervision and stats part: one line on measuring instead of feeling, citing METR's perception gap with its date and the 2026 update.
   - A blog post that carries the full argument with every quote and its limits, fitting between the drafts *constraints-and-feedback-loops* and *trusting-the-result* on branch `claude/project-thread-nqmuw5`; it can link this note as its sources.
   - The stats page is left alone (another thread is redesigning it).
